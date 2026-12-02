#![allow(deprecated)]

use std::borrow::Cow;
use std::path::{Path, PathBuf};

use async_zip::StoredZipEntry;
use async_zip::base::read::seek::ZipFileReader;
use futures_lite::{AsyncBufRead, AsyncSeek};
use tokio_util::compat::{Compat, TokioAsyncReadCompatExt, TokioAsyncWriteCompatExt};

use crate::{IOError, PolyIOResult};

type FileZipReader = ZipFileReader<Compat<tokio::io::BufReader<tokio::fs::File>>>;

async fn open_zip<R: AsyncBufRead + AsyncSeek + Unpin>(
    reader: R,
) -> PolyIOResult<ZipFileReader<R>> {
    Ok(ZipFileReader::new(reader).await?)
}

async fn open_zip_file(zip_path: &Path) -> PolyIOResult<FileZipReader> {
    let file = tokio::fs::File::open(zip_path).await?;
    open_zip(tokio::io::BufReader::new(file).compat()).await
}

fn entry_name(entry: &StoredZipEntry) -> Cow<'_, str> {
    String::from_utf8_lossy(entry.filename().as_bytes())
}

#[tracing::instrument(
    level = "debug",
    skip(data, dest_path),
    fields(
        dest_path = %dest_path.as_ref().display()
    )
)]
pub async fn unzip_bytes(
    data: Vec<u8>,
    dest_path: impl AsRef<std::path::Path>,
) -> PolyIOResult<()> {
    unzip_bytes_filtered(data, None::<fn(&str) -> bool>, dest_path).await
}

#[tracing::instrument(
    level = "debug",
    skip(data, filter_entries, dest_path),
    fields(
        dest_path = %dest_path.as_ref().display()
    )
)]
pub async fn unzip_bytes_filtered(
    data: Vec<u8>,
    filter_entries: Option<impl Fn(&str) -> bool + Send + Sync>,
    dest_path: impl AsRef<std::path::Path>,
) -> PolyIOResult<()> {
    let reader = open_zip(futures_lite::io::Cursor::new(data)).await?;

    extract_entries(
        reader,
        dest_path.as_ref(),
        filter_entries,
        None::<fn(&str) -> String>,
        None,
    )
    .await
}

#[tracing::instrument(
    level = "debug",
    skip(zip_path, dest_path),
    fields(
        zip_path = %zip_path.as_ref().display(),
        dest_path = %dest_path.as_ref().display()
    )
)]
pub async fn extract_zip(
    zip_path: impl AsRef<std::path::Path>,
    dest_path: impl AsRef<std::path::Path>,
) -> PolyIOResult<()> {
    let zip_path = zip_path.as_ref().to_path_buf();
    let dest_path = dest_path.as_ref().to_path_buf();

    off_caller_thread(move || async move {
        extract_zip_filtered(
            zip_path,
            dest_path,
            None::<fn(&str) -> bool>,
            None::<fn(&str) -> String>,
        )
        .await
    })
    .await
}

/// Inflating an archive is CPU work sitting between short async writes, and
/// installs are driven from freya's UI-thread executor, so a large extraction
/// run inline stalls rendering for as long as it takes
async fn off_caller_thread<F, Fut>(work: F) -> PolyIOResult<()>
where
    F: FnOnce() -> Fut + Send + 'static,
    Fut: std::future::Future<Output = PolyIOResult<()>>,
{
    let handle = tokio::runtime::Handle::current();

    tokio::task::spawn_blocking(move || handle.block_on(work()))
        .await
        .map_err(std::io::Error::other)?
}

#[tracing::instrument(
    level = "debug",
    skip(zip_path, dest_path, filter_entries, modify_entry_name),
    fields(
        zip_path = %zip_path.as_ref().display(),
        dest_path = %dest_path.as_ref().display()
    )
)]
pub async fn extract_zip_filtered(
    zip_path: impl AsRef<std::path::Path>,
    dest_path: impl AsRef<std::path::Path>,
    filter_entries: Option<impl Fn(&str) -> bool + Send + Sync>,
    modify_entry_name: Option<impl Fn(&str) -> String>,
) -> PolyIOResult<()> {
    let reader = open_zip_file(zip_path.as_ref()).await?;

    extract_entries(
        reader,
        dest_path.as_ref(),
        filter_entries,
        modify_entry_name,
        None,
    )
    .await
}

pub async fn zip_uncompressed_size(
    zip_path: impl AsRef<std::path::Path>,
    filter: impl Fn(&str) -> bool,
) -> PolyIOResult<u64> {
    let reader = open_zip_file(zip_path.as_ref()).await?;
    let mut total = 0u64;
    for entry in reader.file().entries() {
        if filter(&entry_name(entry)) {
            total = total.saturating_add(entry.uncompressed_size());
        }
    }
    Ok(total)
}

pub async fn extract_zip_limited(
    zip_path: impl AsRef<std::path::Path>,
    dest_path: impl AsRef<std::path::Path>,
    max_bytes: u64,
    filter: impl Fn(&str) -> bool + Send + Sync + 'static,
) -> PolyIOResult<()> {
    let zip_path = zip_path.as_ref().to_path_buf();
    let dest_path = dest_path.as_ref().to_path_buf();

    off_caller_thread(move || async move {
        let reader = open_zip_file(&zip_path).await?;
        extract_entries(
            reader,
            &dest_path,
            Some(filter),
            None::<fn(&str) -> String>,
            Some(max_bytes),
        )
        .await
    })
    .await
}

fn archive_relative_path(name: &str) -> PolyIOResult<PathBuf> {
    let normalized = name.replace('\\', "/");
    if normalized.starts_with('/')
        || normalized.contains(['\0', ':'])
        || normalized.split('/').any(|part| part == "..")
    {
        return Err(std::io::Error::new(
            std::io::ErrorKind::InvalidData,
            "archive entry has an absolute, parent-traversing or invalid path",
        )
        .into());
    }
    Ok(crate::sanitize_path(normalized))
}

/// Reject links in existing destinations, including Windows junction/reparse points.
/// The selected root itself is trusted and canonicalized before checking descendants.
async fn reject_archive_links(root: &Path, relative: &Path) -> PolyIOResult<()> {
    let mut path = root.to_path_buf();
    for component in relative.components() {
        path.push(component);
        match tokio::fs::symlink_metadata(&path).await {
            Ok(metadata) => {
                let linked = metadata.file_type().is_symlink();
                #[cfg(windows)]
                let linked = {
                    use std::os::windows::fs::MetadataExt;
                    linked || metadata.file_attributes() & 0x400 != 0
                };
                if linked {
                    return Err(std::io::Error::new(
                        std::io::ErrorKind::InvalidData,
                        "archive destination contains a symbolic link or reparse point",
                    )
                    .into());
                }
            }
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => {}
            Err(err) => return Err(err.into()),
        }
    }
    Ok(())
}

async fn extract_entries<R: AsyncBufRead + AsyncSeek + Unpin>(
    mut reader: ZipFileReader<R>,
    dest_path: &Path,
    filter_entries: Option<impl Fn(&str) -> bool>,
    modify_entry_name: Option<impl Fn(&str) -> String>,
    max_bytes: Option<u64>,
) -> PolyIOResult<()> {
    let entries = reader.file().entries().to_vec();
    crate::create_dir_all(dest_path).await?;
    let root = tokio::fs::canonicalize(dest_path).await?;
    let mut written = 0u64;

    for (index, entry) in entries.iter().enumerate() {
        let old_name = entry_name(entry);

        if let Some(filter) = &filter_entries
            && !filter(&old_name)
        {
            continue;
        }

        let name: String = modify_entry_name
            .as_ref()
            .map_or_else(|| old_name.to_string(), |modify| modify(&old_name));

        let relative = archive_relative_path(&name)?;
        if relative.as_os_str().is_empty() {
            if old_name.ends_with('/') {
                continue;
            }
            return Err(std::io::Error::new(
                std::io::ErrorKind::InvalidData,
                "archive file has an empty name",
            )
            .into());
        }
        if entry
            .unix_permissions()
            .is_some_and(|mode| mode & 0o170000 == 0o120000)
        {
            return Err(std::io::Error::new(
                std::io::ErrorKind::InvalidData,
                "symbolic links in ZIP archives are not supported",
            )
            .into());
        }
        reject_archive_links(&root, &relative).await?;
        let path = root.join(&relative);

        if old_name.ends_with('/') {
            crate::create_dir_all(&path).await?;
        } else {
            if let Some(parent) = path.parent() {
                crate::create_dir_all(parent).await?;
            }

            // Never truncate an existing file or hard link until the entry succeeds.
            let mut scratch = async_tempfile::TempFile::new_in(path.parent().unwrap()).await?;
            let writer = tokio::io::BufWriter::new(&mut scratch);
            let mut writer = writer.compat_write();
            let entry_reader = reader.reader_without_entry(index).await?;

            match max_bytes {
                Some(max) => {
                    let remaining = max.saturating_sub(written);
                    let limited =
                        futures_lite::AsyncReadExt::take(entry_reader, remaining.saturating_add(1));
                    written += futures_lite::io::copy(limited, &mut writer).await?;
                    if written > max {
                        return Err(IOError::IOError(std::io::Error::other(format!(
                            "the archive unpacks to more than the {max} bytes it declares"
                        ))));
                    }
                }
                None => {
                    futures_lite::io::copy(entry_reader, &mut writer).await?;
                }
            }

            futures_lite::AsyncWriteExt::flush(&mut writer).await?;
            drop(writer);
            #[cfg(unix)]
            if let Some(mode) = entry
                .unix_permissions()
                .map(u32::from)
                .filter(|mode| mode & 0o777 != 0)
            {
                use std::os::unix::fs::PermissionsExt;

                let mode = (mode & 0o777) | 0o600;
                tokio::fs::set_permissions(
                    scratch.file_path(),
                    std::fs::Permissions::from_mode(mode),
                )
                .await?;
            }
            reject_archive_links(&root, &relative).await?;
            crate::rename(scratch.file_path(), &path).await?;
        }
    }

    Ok(())
}

/// Ceiling on a single entry read by [`read_zip_file_entries`] mod manifests,
/// icons and bundle overrides sit far below it a decompression bomb does not
pub const MAX_ZIP_ENTRY_BYTES: u64 = 16 * 1024 * 1024;

/// Each matching entry is read fully into memory so this is for small files
/// not large archives
///
/// Entries claiming or producing more than [`MAX_ZIP_ENTRY_BYTES`] are skipped
#[tracing::instrument(
    level = "debug",
    skip(zip_path, filter),
    fields(zip_path = %zip_path.as_ref().display())
)]
pub async fn read_zip_file_entries(
    zip_path: impl AsRef<std::path::Path>,
    filter: impl Fn(&str) -> bool,
) -> PolyIOResult<Vec<(String, Vec<u8>)>> {
    let zip_path = zip_path.as_ref();
    let mut reader = open_zip_file(zip_path).await?;
    let entries = reader.file().entries().to_vec();

    let mut out = Vec::new();
    for (index, entry) in entries.iter().enumerate() {
        let Ok(name) = entry.filename().as_str() else {
            continue;
        };
        let name = name.to_string();

        if name.ends_with('/') || !filter(&name) {
            continue;
        }

        let uncompressed_size = entry.uncompressed_size();
        if uncompressed_size > MAX_ZIP_ENTRY_BYTES {
            tracing::warn!(
                "skipping '{name}' in {}: declares {uncompressed_size} bytes over the {MAX_ZIP_ENTRY_BYTES} byte entry cap",
                zip_path.display(),
            );
            continue;
        }

        let entry_reader = reader.reader_without_entry(index).await?;
        let mut data = Vec::new();
        futures_lite::AsyncReadExt::read_to_end(
            &mut futures_lite::AsyncReadExt::take(entry_reader, MAX_ZIP_ENTRY_BYTES + 1),
            &mut data,
        )
        .await?;

        if data.len() as u64 > MAX_ZIP_ENTRY_BYTES {
            tracing::warn!(
                "skipping '{name}' in {}: decompressed past the {MAX_ZIP_ENTRY_BYTES} byte entry cap",
                zip_path.display()
            );
            continue;
        }

        out.push((name, data));
    }

    Ok(out)
}

pub async fn read_zip_bytes_entry<K: Ord>(
    data: Vec<u8>,
    rank: impl Fn(&str) -> Option<K>,
) -> PolyIOResult<Option<(String, Vec<u8>)>> {
    let mut reader = open_zip(futures_lite::io::Cursor::new(data)).await?;
    let mut candidates: Vec<(K, String, usize, u64)> = Vec::new();
    for (index, entry) in reader.file().entries().iter().enumerate() {
        let Ok(name) = entry.filename().as_str() else {
            continue;
        };
        if name.ends_with('/') {
            continue;
        }
        let Some(key) = rank(name) else {
            continue;
        };
        candidates.push((key, name.to_string(), index, entry.uncompressed_size()));
    }
    candidates.sort_by(|a, b| a.0.cmp(&b.0).then_with(|| a.1.cmp(&b.1)));

    for (_, name, index, declared) in candidates {
        if declared > MAX_ZIP_ENTRY_BYTES {
            continue;
        }
        let entry_reader = reader.reader_without_entry(index).await?;
        let mut data = Vec::new();
        futures_lite::AsyncReadExt::read_to_end(
            &mut futures_lite::AsyncReadExt::take(entry_reader, MAX_ZIP_ENTRY_BYTES + 1),
            &mut data,
        )
        .await?;
        if data.len() as u64 <= MAX_ZIP_ENTRY_BYTES {
            return Ok(Some((name, data)));
        }
    }

    Ok(None)
}

/// Entries over [`MAX_ZIP_ENTRY_BYTES`] are skipped
pub async fn read_zip_bytes_entries(
    data: Vec<u8>,
    filter: impl Fn(&str) -> bool,
) -> PolyIOResult<Vec<(String, Vec<u8>)>> {
    let mut reader = open_zip(futures_lite::io::Cursor::new(data)).await?;
    let mut entries: Vec<(String, usize)> = Vec::new();
    for (index, entry) in reader.file().entries().iter().enumerate() {
        let Ok(name) = entry.filename().as_str() else {
            continue;
        };
        if !name.ends_with('/') && filter(name) && entry.uncompressed_size() <= MAX_ZIP_ENTRY_BYTES
        {
            entries.push((name.to_string(), index));
        }
    }

    let mut out = Vec::with_capacity(entries.len());
    for (name, index) in entries {
        let entry_reader = reader.reader_without_entry(index).await?;
        let mut data = Vec::new();
        futures_lite::AsyncReadExt::read_to_end(
            &mut futures_lite::AsyncReadExt::take(entry_reader, MAX_ZIP_ENTRY_BYTES + 1),
            &mut data,
        )
        .await?;
        if data.len() as u64 <= MAX_ZIP_ENTRY_BYTES {
            out.push((name, data));
        }
    }

    Ok(out)
}

pub const MAX_STREAMED_ENTRY_BYTES: u64 = 1024 * 1024 * 1024;

pub const MAX_METADATA_ENTRY_BYTES: u64 = 64 * 1024 * 1024;

pub struct ZipEntryCursor {
    reader: FileZipReader,
    indices: std::collections::HashMap<String, usize>,
}

impl ZipEntryCursor {
    #[tracing::instrument(level = "debug", skip(zip_path, filter), fields(zip_path = %zip_path.as_ref().display()))]
    pub async fn open(
        zip_path: impl AsRef<std::path::Path>,
        filter: impl Fn(&str) -> bool,
    ) -> PolyIOResult<Self> {
        let reader = open_zip_file(zip_path.as_ref()).await?;

        let mut indices = std::collections::HashMap::new();
        for (index, entry) in reader.file().entries().iter().enumerate() {
            let Ok(name) = entry.filename().as_str() else {
                continue;
            };
            if name.ends_with('/') || !filter(name) {
                continue;
            }
            indices.insert(name.to_string(), index);
        }

        Ok(Self { reader, indices })
    }

    pub fn names(&self) -> impl Iterator<Item = &String> {
        self.indices.keys()
    }

    #[must_use]
    pub fn uncompressed_size(&self, name: &str) -> Option<u64> {
        let index = *self.indices.get(name)?;
        Some(self.reader.file().entries()[index].uncompressed_size())
    }

    pub async fn read(&mut self, name: &str) -> PolyIOResult<Vec<u8>> {
        let index = *self
            .indices
            .get(name)
            .ok_or_else(|| IOError::FileNotFoundInZip {
                file_name: name.to_string(),
            })?;

        let declared = self.reader.file().entries()[index].uncompressed_size();
        if declared > MAX_STREAMED_ENTRY_BYTES {
            return Err(IOError::IOError(std::io::Error::other(format!(
                "'{name}' declares {declared} bytes, over the {MAX_STREAMED_ENTRY_BYTES} byte limit"
            ))));
        }

        let entry_reader = self.reader.reader_without_entry(index).await?;
        let mut data = Vec::with_capacity(usize::try_from(declared).unwrap_or_default());
        futures_lite::AsyncReadExt::read_to_end(
            &mut futures_lite::AsyncReadExt::take(entry_reader, MAX_STREAMED_ENTRY_BYTES + 1),
            &mut data,
        )
        .await?;

        if data.len() as u64 > MAX_STREAMED_ENTRY_BYTES {
            return Err(IOError::IOError(std::io::Error::other(format!(
                "'{name}' decompressed past the {MAX_STREAMED_ENTRY_BYTES} byte limit"
            ))));
        }

        Ok(data)
    }
}

#[tracing::instrument(
    level = "debug",
    skip(zip_path),
    fields(zip_path = %zip_path.as_ref().display())
)]
pub async fn zip_entry_names(zip_path: impl AsRef<std::path::Path>) -> PolyIOResult<Vec<String>> {
    let reader = open_zip_file(zip_path.as_ref()).await?;

    Ok(reader
        .file()
        .entries()
        .iter()
        .filter_map(|entry| entry.filename().as_str().ok().map(ToString::to_string))
        .collect())
}

/// Returns a zip file entry's bytes without reading the entire file into memory
#[tracing::instrument(level = "debug", skip(reader))]
pub async fn try_read_zip_entry_bytes<R>(reader: R, file_name: &str) -> PolyIOResult<Vec<u8>>
where
    R: tokio::io::AsyncRead + tokio::io::AsyncBufRead + tokio::io::AsyncSeek + Unpin,
{
    let mut zip_reader = open_zip(reader.compat()).await?;

    let index = zip_reader
        .file()
        .entries()
        .iter()
        .position(|entry| entry.filename().as_bytes() == file_name.as_bytes())
        .ok_or_else(|| IOError::FileNotFoundInZip {
            file_name: file_name.to_string(),
        })?;

    let entry_reader = zip_reader.reader_without_entry(index).await?;

    let mut data: Vec<u8> = Vec::new();

    futures_lite::AsyncReadExt::read_to_end(
        &mut futures_lite::AsyncReadExt::take(entry_reader, MAX_METADATA_ENTRY_BYTES + 1),
        &mut data,
    )
    .await?;

    if data.len() as u64 > MAX_METADATA_ENTRY_BYTES {
        return Err(IOError::IOError(std::io::Error::other(format!(
            "'{file_name}' is over the {MAX_METADATA_ENTRY_BYTES} byte limit"
        ))));
    }

    Ok(data)
}

#[tracing::instrument(
    level = "debug",
    skip(archive, dest),
    fields(
        archive = %archive.as_ref().display(),
        dest = %dest.as_ref().display(),
    )
)]
pub async fn extract_tar_gz(
    archive: impl AsRef<std::path::Path>,
    dest: impl AsRef<std::path::Path>,
) -> PolyIOResult<()> {
    let archive = archive.as_ref().to_path_buf();
    let dest = dest.as_ref().to_path_buf();

    off_caller_thread(move || async move {
        crate::create_dir_all(&dest).await?;

        let file = tokio::fs::File::open(archive).await?;
        let buf_reader = tokio::io::BufReader::new(file);
        let gzip_decoder = async_compression::tokio::bufread::GzipDecoder::new(buf_reader);

        let mut tar_archive = tokio_tar::ArchiveBuilder::new(gzip_decoder)
            .set_preserve_permissions(true)
            .build();
        tar_archive.unpack(dest).await?;

        Ok(())
    })
    .await
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn an_oversized_entry_is_refused_instead_of_read() {
        let dir = std::env::temp_dir().join(format!("polyio-entry-cap-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("bomb.zip");

        let file = tokio::fs::File::create(&path).await.unwrap();
        let mut writer = async_zip::tokio::write::ZipFileWriter::with_tokio(file);
        let builder = async_zip::ZipEntryBuilder::new(
            "big.json".to_string().into(),
            async_zip::Compression::Deflate,
        );
        let zeros = vec![0u8; (MAX_METADATA_ENTRY_BYTES + 1) as usize];
        writer.write_entry_whole(builder, &zeros).await.unwrap();
        let builder = async_zip::ZipEntryBuilder::new(
            "small.json".to_string().into(),
            async_zip::Compression::Deflate,
        );
        writer.write_entry_whole(builder, b"{}").await.unwrap();
        writer.close().await.unwrap();

        let open =
            || async { tokio::io::BufReader::new(tokio::fs::File::open(&path).await.unwrap()) };
        assert!(
            try_read_zip_entry_bytes(open().await, "big.json")
                .await
                .is_err()
        );
        assert_eq!(
            try_read_zip_entry_bytes(open().await, "small.json")
                .await
                .unwrap(),
            b"{}"
        );

        std::fs::remove_dir_all(&dir).ok();
    }
}

#[cfg(test)]
mod limit_tests {
    use super::*;

    #[tokio::test]
    async fn extraction_stops_at_the_limit() {
        let dir = std::env::temp_dir().join(format!("polyio-extract-limit-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let zip = dir.join("archive.zip");

        let file = tokio::fs::File::create(&zip).await.unwrap();
        let mut writer = async_zip::tokio::write::ZipFileWriter::with_tokio(file);
        for (name, size) in [("a.bin", 600usize), ("b.bin", 600)] {
            let builder = async_zip::ZipEntryBuilder::new(
                name.to_string().into(),
                async_zip::Compression::Deflate,
            );
            writer
                .write_entry_whole(builder, &vec![7u8; size])
                .await
                .unwrap();
        }
        writer.close().await.unwrap();

        assert_eq!(zip_uncompressed_size(&zip, |_| true).await.unwrap(), 1200);
        assert_eq!(
            zip_uncompressed_size(&zip, |name| name == "a.bin")
                .await
                .unwrap(),
            600
        );
        assert!(
            extract_zip_limited(&zip, dir.join("small"), 1000, |_| true)
                .await
                .is_err()
        );
        extract_zip_limited(&zip, dir.join("exact"), 1200, |_| true)
            .await
            .unwrap();
        assert_eq!(std::fs::read(dir.join("exact/b.bin")).unwrap().len(), 600);
        extract_zip_limited(&zip, dir.join("only-a"), 600, |name| name == "a.bin")
            .await
            .unwrap();
        assert!(dir.join("only-a/a.bin").is_file());
        assert!(!dir.join("only-a/b.bin").exists());

        std::fs::remove_dir_all(&dir).ok();
    }
}

#[cfg(test)]
mod extraction_safety_tests {
    use super::*;

    async fn zip(root: &Path, name: &str, body: &[u8]) -> PathBuf {
        let path = root.join("test.zip");
        let file = tokio::fs::File::create(&path).await.unwrap();
        let mut writer = async_zip::tokio::write::ZipFileWriter::with_tokio(file);
        writer
            .write_entry_whole(
                async_zip::ZipEntryBuilder::new(
                    name.to_string().into(),
                    async_zip::Compression::Deflate,
                ),
                body,
            )
            .await
            .unwrap();
        writer.close().await.unwrap();
        path
    }

    #[test]
    fn absolute_and_parent_paths_are_rejected_on_every_platform() {
        for name in [
            "../escape",
            "a/../../escape",
            "/absolute",
            "C:/absolute",
            "C:relative",
            "a\\..\\escape",
            "a\0b",
        ] {
            assert!(archive_relative_path(name).is_err(), "{name:?}");
        }
        assert_eq!(
            archive_relative_path("mods/nested/example.jar").unwrap(),
            PathBuf::from("mods/nested/example.jar")
        );
    }

    #[tokio::test]
    async fn a_failed_entry_preserves_the_original_file() {
        let root = async_tempfile::TempDir::new().await.unwrap();
        let dest = root.dir_path().join("instance");
        tokio::fs::create_dir(&dest).await.unwrap();
        tokio::fs::write(dest.join("settings.txt"), b"original")
            .await
            .unwrap();
        let archive = zip(root.dir_path(), "settings.txt", b"oversized replacement").await;
        assert!(
            extract_zip_limited(archive, &dest, 2, |_| true)
                .await
                .is_err()
        );
        assert_eq!(
            tokio::fs::read(dest.join("settings.txt")).await.unwrap(),
            b"original"
        );
    }

    #[cfg(unix)]
    #[tokio::test]
    async fn an_existing_symlink_cannot_redirect_extraction() {
        let root = async_tempfile::TempDir::new().await.unwrap();
        let outside = root.dir_path().join("outside");
        let dest = root.dir_path().join("instance");
        tokio::fs::create_dir(&outside).await.unwrap();
        tokio::fs::create_dir(&dest).await.unwrap();
        tokio::fs::symlink(&outside, dest.join("mods"))
            .await
            .unwrap();
        let archive = zip(root.dir_path(), "mods/payload.jar", b"payload").await;
        assert!(extract_zip(archive, &dest).await.is_err());
        assert!(!outside.join("payload.jar").exists());
    }

    #[cfg(unix)]
    #[tokio::test]
    async fn replacing_a_hard_link_does_not_modify_its_other_target() {
        let root = async_tempfile::TempDir::new().await.unwrap();
        let original = root.dir_path().join("original");
        let dest = root.dir_path().join("instance");
        tokio::fs::create_dir(&dest).await.unwrap();
        tokio::fs::write(&original, b"original").await.unwrap();
        tokio::fs::hard_link(&original, dest.join("settings.txt"))
            .await
            .unwrap();
        let archive = zip(root.dir_path(), "settings.txt", b"replacement").await;
        extract_zip(archive, &dest).await.unwrap();
        assert_eq!(tokio::fs::read(original).await.unwrap(), b"original");
        assert_eq!(
            tokio::fs::read(dest.join("settings.txt")).await.unwrap(),
            b"replacement"
        );
    }
}
