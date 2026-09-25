// Parses a comma-separated "name:version, name:version" string (as produced by
// the backend's combined pca_rdl_version, e.g. "core:0.9.1, equipment:0.9.1")
// into a list of { name, version } pairs for per-module display.
export function parseModuleVersions(value) {
  if (!value || typeof value !== 'string') return [];
  return value
    .split(',')
    .map((part) => {
      const [name, version] = part.split(':').map((s) => s?.trim());
      return { name, version };
    })
    .filter((m) => m.name && m.version);
}
