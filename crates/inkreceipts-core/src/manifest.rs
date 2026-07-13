use crate::error::{Error, ErrorKind, Result};
use crate::limits::{MAX_ACTION_ID_LEN, MAX_ARTIFACTS, MAX_MEDIA_TYPE_LEN, MAX_PATH_HINT_LEN};
use crate::types::{BoundedBytes, Sha256Digest};

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ArtifactType {
    Manifest,
    ModelInput,
    ModelOutput,
    Policy,
    ControlEvidence,
    Other,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct MediaType<'a> {
    pub value: BoundedBytes<'a, MAX_MEDIA_TYPE_LEN>,
}

impl<'a> MediaType<'a> {
    pub fn new(value: BoundedBytes<'a, MAX_MEDIA_TYPE_LEN>) -> Result<Self> {
        let media_type = Self { value };
        media_type.validate()?;
        Ok(media_type)
    }

    pub fn validate(&self) -> Result<()> {
        let bytes = self.value.as_bytes();
        if !bytes.contains(&b'/') {
            return Err(Error::new(
                ErrorKind::InvalidValue,
                "media type must contain '/'",
            ));
        }
        if bytes.iter().any(|byte| byte.is_ascii_whitespace()) {
            return Err(Error::new(
                ErrorKind::InvalidByte,
                "media type must not contain whitespace",
            ));
        }
        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ArtifactRef<'a> {
    pub artifact_type: ArtifactType,
    pub media_type: MediaType<'a>,
    pub path_hash: Sha256Digest,
    pub size_bytes: u64,
    pub content_hash: Sha256Digest,
    pub schema_hash: Option<Sha256Digest>,
    pub path_hint: BoundedBytes<'a, MAX_PATH_HINT_LEN>,
}

impl<'a> ArtifactRef<'a> {
    pub fn new(
        artifact_type: ArtifactType,
        media_type: MediaType<'a>,
        path_hash: Sha256Digest,
        size_bytes: u64,
        content_hash: Sha256Digest,
        schema_hash: Option<Sha256Digest>,
        path_hint: BoundedBytes<'a, MAX_PATH_HINT_LEN>,
    ) -> Result<Self> {
        let artifact = Self {
            artifact_type,
            media_type,
            path_hash,
            size_bytes,
            content_hash,
            schema_hash,
            path_hint,
        };
        artifact.validate()?;
        Ok(artifact)
    }

    pub fn validate(&self) -> Result<()> {
        self.media_type.validate()?;
        self.path_hash
            .validate_non_zero("artifact path_hash must not be zero")?;
        self.content_hash
            .validate_non_zero("artifact content_hash must not be zero")?;
        if let Some(schema_hash) = self.schema_hash {
            schema_hash.validate_non_zero("artifact schema_hash must not be zero")?;
        }
        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ManifestBinding<'a> {
    pub action_id: BoundedBytes<'a, MAX_ACTION_ID_LEN>,
    pub manifest_hash: Sha256Digest,
    pub artifacts: &'a [ArtifactRef<'a>],
}

impl<'a> ManifestBinding<'a> {
    pub fn new(
        action_id: BoundedBytes<'a, MAX_ACTION_ID_LEN>,
        manifest_hash: Sha256Digest,
        artifacts: &'a [ArtifactRef<'a>],
    ) -> Result<Self> {
        let binding = Self {
            action_id,
            manifest_hash,
            artifacts,
        };
        binding.validate()?;
        Ok(binding)
    }

    pub fn validate(&self) -> Result<()> {
        self.manifest_hash
            .validate_non_zero("manifest binding manifest_hash must not be zero")?;
        if self.artifacts.is_empty() {
            return Err(Error::new(
                ErrorKind::MissingField,
                "manifest must include at least one artifact",
            ));
        }
        if self.artifacts.len() > MAX_ARTIFACTS {
            return Err(Error::new(
                ErrorKind::Bounds,
                "manifest exceeds maximum artifact count",
            ));
        }
        for artifact in self.artifacts {
            artifact.validate()?;
        }
        Ok(())
    }
}
