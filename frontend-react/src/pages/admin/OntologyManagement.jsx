import React, { useEffect, useState } from 'react';
import {
  Box, Typography, Paper, Button, LinearProgress, Alert, Skeleton,
  Dialog, DialogTitle, DialogContent, DialogActions, TextField,
  Collapse, Chip, Divider,
} from '@mui/material';
import {
  CloudUpload as UploadIcon,
  CheckCircle as SuccessIcon,
  Add as AddIcon,
  Remove as RemoveIcon,
} from '@mui/icons-material';
import toast from 'react-hot-toast';
import { ontologyAPI } from '../../api/client';
import { parseModuleVersions } from '../../utils/parseModuleVersions';

const CORE_STATUS_FIELDS = [
  { label: 'Version', key: 'pca_rdl_version' },
  { label: 'Classes', key: 'pca_class_count' },
  { label: 'Qualities', key: 'qualities_count' },
  { label: 'Activities', key: 'activities_count' },
];

const CUSTOM_STATUS_FIELDS = [
  { label: 'Classes', key: 'classes_count' },
  { label: 'Qualities', key: 'qualities_count' },
  { label: 'Activities', key: 'activities_count' },
];

const formatValue = (value) => {
  if (value === undefined || value === null || value === '') return '-';
  if (typeof value === 'number') return new Intl.NumberFormat('en-US').format(value);
  return value;
};

const isValidExtension = (filename) => {
  const allowed = ['.rdf', '.ttl', '.owl'];
  const extension = filename?.slice(filename.lastIndexOf('.')).toLowerCase();
  return allowed.includes(extension);
};

const NamedGraphRow = ({ graph, expanded, onToggle, statusData, loadingStatus }) => {
  const fields = graph.type === 'core' ? CORE_STATUS_FIELDS : CUSTOM_STATUS_FIELDS;

  return (
    <Box>
      <Box
        display="flex"
        alignItems="center"
        gap={1.5}
        px={2}
        onClick={onToggle}
        sx={{
          cursor: 'pointer',
          borderRadius: 1,
          '&:hover': { bgcolor: 'action.hover' },
          transition: 'background-color 0.15s',
        }}
      >
        <Box sx={{ color: 'text.secondary', display: 'flex', alignItems: 'center', flexShrink: 0 }}>
          {expanded ? <RemoveIcon fontSize="small" /> : <AddIcon fontSize="small" />}
        </Box>
        <Typography
          variant="body2"
          sx={{ fontFamily: 'monospace', flex: 1, minWidth: 0, wordBreak: 'break-all', fontSize: '0.8rem' }}
        >
          {graph.named_graph}
        </Typography>
      </Box>

      <Collapse in={expanded} timeout="auto" unmountOnExit>
        <Box px={5} pb={2}>
          {loadingStatus ? (
            <Box display="flex" gap={4}>
              {[1, 2, 3].map((i) => <Skeleton key={i} width={72} height={52} />)}
            </Box>
          ) : statusData?.error ? (
            <Alert severity="error" sx={{ py: 0.5 }}>{statusData.error}</Alert>
          ) : (
            <Box display="flex" gap={4} flexWrap="wrap">
              {fields.map(({ label, key }) => {
                const moduleVersions = key === 'pca_rdl_version'
                  ? parseModuleVersions(statusData?.[key])
                  : [];
                return (
                  <Box key={key}>
                    <Typography variant="caption" color="text.secondary" display="block">{label}</Typography>
                    {moduleVersions.length > 0 ? (
                      <Box display="flex" gap={0.5} flexWrap="wrap" mt={0.5}>
                        {moduleVersions.map(({ name, version }) => (
                          <Chip key={name} size="small" label={`${name}: ${version}`} />
                        ))}
                      </Box>
                    ) : (
                      <Typography variant="h6" fontWeight={700}>{formatValue(statusData?.[key])}</Typography>
                    )}
                  </Box>
                );
              })}
            </Box>
          )}
        </Box>
      </Collapse>
    </Box>
  );
};

const GraphGroup = ({ title, graphs, expandedGraphs, graphStatuses, loadingStatuses, onToggle }) => (
  <Box>
    <Box display="flex" alignItems="center" gap={1} px={2} mb={0.5}>
      <Chip
        label={title}
        size="small"
        color={title === 'Core' ? 'primary' : 'secondary'}
        variant="outlined"
      />
      <Typography variant="caption" color="text.secondary">
        {graphs.length} graph{graphs.length !== 1 ? 's' : ''}
      </Typography>
    </Box>
    {graphs.length === 0 ? (
      <Typography variant="body2" color="text.secondary" px={2} pb={1}>
        No {title.toLowerCase()} named graphs.
      </Typography>
    ) : (
      graphs.map((graph, idx) => (
        <React.Fragment key={graph.named_graph}>
          <NamedGraphRow
            graph={graph}
            expanded={!!expandedGraphs[graph.named_graph]}
            onToggle={() => onToggle(graph)}
            statusData={graphStatuses[graph.named_graph]}
            loadingStatus={!!loadingStatuses[graph.named_graph]}
          />
          {idx < graphs.length - 1 && <Divider sx={{ mx: 2 }} />}
        </React.Fragment>
      ))
    )}
  </Box>
);

const FileDropZone = ({ file, onFile }) => {
  const [dragging, setDragging] = useState(false);

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    const dropped = e.dataTransfer.files[0];
    if (dropped) onFile(dropped);
  };

  return (
    <Paper
      variant="outlined"
      onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      sx={{
        p: 3, borderRadius: 2, textAlign: 'center', cursor: 'pointer',
        borderStyle: 'dashed', borderWidth: 2,
        borderColor: dragging ? 'primary.main' : 'divider',
        bgcolor: dragging ? 'primary.50' : 'background.paper',
        transition: 'all 0.2s',
      }}
      onClick={() => document.getElementById('upload-pca').click()}
    >
      <input
        id="upload-pca"
        type="file"
        hidden
        accept=".rdf,.ttl,.owl"
        onChange={(e) => onFile(e.target.files?.[0])}
      />
      <UploadIcon sx={{ fontSize: 36, color: 'text.disabled', mb: 1 }} />
      <Typography fontWeight={600} gutterBottom>Drop PCA RDL file here</Typography>
      <Typography variant="body2" color="text.secondary">
        Supported formats: RDF, TTL, OWL
      </Typography>
      {file && (
        <Alert severity="success" sx={{ mt: 1.5, textAlign: 'left' }}>
          ✓ {file.name}
        </Alert>
      )}
    </Paper>
  );
};

const MetadataDialog = ({ open, file, onClose, onSubmit, loading }) => {
  const [source, setSource] = useState('');
  const [namedGraph, setNamedGraph] = useState('');
  const [sourceError, setSourceError] = useState('');
  const [graphError, setGraphError] = useState('');

  const handleSubmit = () => {
    setSourceError('');
    setGraphError('');
    if (!source.trim()) { setSourceError('Source is required'); return; }
    if (!namedGraph.trim()) { setGraphError('Named Graph is required'); return; }
    onSubmit(source, namedGraph);
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Configure Ontology Load</DialogTitle>
      <DialogContent sx={{ pt: 2 }}>
        <Typography variant="body2" color="text.secondary" mb={2}>
          {file?.name && <>Configuring: <strong>{file.name}</strong></>}
        </Typography>
        <TextField
          fullWidth
          label="Source"
          placeholder="e.g., POSCCAESAR, Internal"
          value={source}
          onChange={(e) => setSource(e.target.value)}
          error={!!sourceError}
          helperText={sourceError}
          margin="normal"
          disabled={loading}
        />
        <TextField
          fullWidth
          label="Named Graph"
          placeholder="e.g., http://example.com/pca-rdl"
          value={namedGraph}
          onChange={(e) => setNamedGraph(e.target.value)}
          error={!!graphError}
          helperText={graphError}
          margin="normal"
          disabled={loading}
        />
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={loading}>Cancel</Button>
        <Button
          onClick={handleSubmit}
          variant="contained"
          disabled={loading || !source.trim() || !namedGraph.trim()}
        >
          {loading ? 'Loading...' : 'Load Ontology'}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export const OntologyManagement = () => {
  const [pcaFile, setPcaFile] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [successMessage, setSuccessMessage] = useState('');

  const [namedGraphs, setNamedGraphs] = useState([]);
  const [graphsLoading, setGraphsLoading] = useState(false);
  const [expandedGraphs, setExpandedGraphs] = useState({});
  const [graphStatuses, setGraphStatuses] = useState({});
  const [loadingStatuses, setLoadingStatuses] = useState({});

  useEffect(() => {
    fetchNamedGraphs();
  }, []);

  const fetchNamedGraphs = async () => {
    setGraphsLoading(true);
    try {
      const response = await ontologyAPI.getNamedGraphs();
      setNamedGraphs(response.data.named_graphs || []);
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to load named graphs.');
    } finally {
      setGraphsLoading(false);
    }
  };

  const handleToggleGraph = async (graph) => {
    const { named_graph, type } = graph;
    const isExpanded = expandedGraphs[named_graph];

    setExpandedGraphs((prev) => ({ ...prev, [named_graph]: !isExpanded }));

    if (!isExpanded && !graphStatuses[named_graph] && !loadingStatuses[named_graph]) {
      setLoadingStatuses((prev) => ({ ...prev, [named_graph]: true }));
      try {
        const response = type === 'core'
          ? await ontologyAPI.getStatus()
          : await ontologyAPI.getCustomStatus(named_graph);
        setGraphStatuses((prev) => ({ ...prev, [named_graph]: response.data }));
      } catch (err) {
        setGraphStatuses((prev) => ({
          ...prev,
          [named_graph]: { error: err?.response?.data?.detail || 'Failed to load status.' },
        }));
      } finally {
        setLoadingStatuses((prev) => ({ ...prev, [named_graph]: false }));
      }
    }
  };

  const handleFileSelect = (file) => {
    if (!file) return;
    if (!isValidExtension(file.name)) {
      setError('Invalid file type. Please upload a valid PCA RDL ontology file (.rdf, .ttl, or .owl).');
      return;
    }
    setError('');
    setPcaFile(file);
    setDialogOpen(true);
  };

  const handleLoadOntology = async (source, namedGraph) => {
    if (!pcaFile) { setError('No file selected'); return; }

    const formData = new FormData();
    formData.append('pca_file', pcaFile);
    formData.append('source', source);
    formData.append('named_graph', namedGraph);

    try {
      setLoading(true);
      setProgress(10);
      setError('');

      const response = await ontologyAPI.loadOntology(formData, {
        onUploadProgress: (event) => {
          if (event.total) {
            setProgress(Math.min(90, Math.round((event.loaded * 100) / event.total * 0.8) + 10));
          }
        },
      });

      setProgress(100);
      const { message, replaced_classes, checked_graphs } = response.data;
      const extra = replaced_classes > 0
        ? ` Cleaned ${replaced_classes} class(es) from ${checked_graphs} custom graph(s).`
        : '';
      setSuccessMessage(`${message}${extra}`);
      toast.success('Ontology loaded successfully!');

      setTimeout(() => {
        setDialogOpen(false);
        setPcaFile(null);
        setProgress(0);
        setSuccessMessage('');
        setGraphStatuses({});
        setExpandedGraphs({});
        fetchNamedGraphs();
      }, 1500);
    } catch (err) {
      const errorMsg = err?.response?.data?.detail || 'Failed to load ontology. Please try again.';
      setError(errorMsg);
      toast.error(errorMsg);
      setProgress(0);
    } finally {
      setLoading(false);
    }
  };

  const coreGraphs = namedGraphs.filter((g) => g.type === 'core');
  const customGraphs = namedGraphs.filter((g) => g.type === 'custom');

  return (
    <Box>
      <Typography variant="h4" component="h1" fontWeight={700} mb={3}>
        Ontology Management
      </Typography>

      {error && <Alert severity="error" sx={{ mb: 3 }}>{error}</Alert>}

      <Paper sx={{ p: 3, borderRadius: 2, mb: 3 }}>
        <Box display="flex" alignItems="flex-start" justifyContent="space-between" mb={2}>
          <Box>
            <Typography variant="h6" fontWeight={600}>Named Graphs</Typography>
            <Typography variant="body2" color="text.secondary">
              Existing ontology data in GraphDB, grouped by type. Click a graph to view its status.
            </Typography>
          </Box>
          <Button size="small" onClick={fetchNamedGraphs} disabled={graphsLoading}>
            Refresh
          </Button>
        </Box>

        {graphsLoading ? (
          <Box>
            {[1, 2, 3].map((i) => <Skeleton key={i} height={48} sx={{ mb: 0.5 }} />)}
          </Box>
        ) : namedGraphs.length === 0 ? (
          <Alert severity="info">No named graphs found. Upload an ontology to get started.</Alert>
        ) : (
          <>
            <GraphGroup
              title="Core"
              graphs={coreGraphs}
              expandedGraphs={expandedGraphs}
              graphStatuses={graphStatuses}
              loadingStatuses={loadingStatuses}
              onToggle={handleToggleGraph}
            />
            {coreGraphs.length > 0 && customGraphs.length > 0 && <Divider sx={{ my: 2 }} />}
            <GraphGroup
              title="Custom"
              graphs={customGraphs}
              expandedGraphs={expandedGraphs}
              graphStatuses={graphStatuses}
              loadingStatuses={loadingStatuses}
              onToggle={handleToggleGraph}
            />
          </>
        )}
      </Paper>

      <Paper sx={{ p: 3, borderRadius: 2 }}>
        <Typography variant="h6" fontWeight={600} mb={0.5}>Load PCA RDL Ontology</Typography>
        <Typography variant="body2" color="text.secondary" mb={3}>
          Upload a PCA RDL ontology file (RDF, TTL, or OWL format) to synchronize with GraphDB.
        </Typography>

        <Box mb={3}>
          <FileDropZone file={pcaFile} onFile={handleFileSelect} />
          {pcaFile && (
            <Button
              size="small"
              color="error"
              sx={{ mt: 0.5 }}
              onClick={() => { setPcaFile(null); setError(''); }}
              disabled={loading}
            >
              Remove
            </Button>
          )}
        </Box>

        {successMessage && (
          <Alert severity="success" icon={<SuccessIcon />} sx={{ mb: 2 }}>
            {successMessage}
          </Alert>
        )}

        {loading && (
          <Box sx={{ mb: 2 }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
              <Typography variant="caption" color="text.secondary" fontWeight={600}>PROCESSING</Typography>
              <Typography variant="caption" color="primary.main" fontWeight={700}>{progress}%</Typography>
            </Box>
            <LinearProgress variant="determinate" value={progress} sx={{ height: 6, borderRadius: 3 }} />
          </Box>
        )}
      </Paper>

      <MetadataDialog
        open={dialogOpen}
        file={pcaFile}
        onClose={() => { if (!loading) { setDialogOpen(false); setPcaFile(null); } }}
        onSubmit={handleLoadOntology}
        loading={loading}
      />
    </Box>
  );
};
