"""Storage of the static files."""
from whitenoise.storage import CompressedManifestStaticFilesStorage


class PageStaticFilesStorage(CompressedManifestStaticFilesStorage):
    """Leave the source map lines of the shared page alone.

    The minified Bootstrap files name source maps that the page does not
    include, and collectstatic fails on a missing file.
    """

    patterns = tuple(
        (extension, tuple(
            pattern for pattern in patterns
            if 'sourceMappingURL' not in (pattern if isinstance(pattern, str) else pattern[0])
        ))
        for extension, patterns in CompressedManifestStaticFilesStorage.patterns
    )
