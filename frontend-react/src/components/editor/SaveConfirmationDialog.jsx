import React from 'react';
import { Dialog, DialogTitle, DialogContent, DialogActions, Button, Typography } from '@mui/material';
import { CheckCircleOutline as SuccessIcon, History as HistoryIcon, Download as DownloadIcon, Edit as EditIcon } from '@mui/icons-material';

export const SaveConfirmationDialog = ({ open, onClose, version, savedAt, onViewHistory, onExport }) => {
  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle sx={{ display: 'flex', alignItems: 'center', gap: 1, color: 'success.main' }}>
        <SuccessIcon />
        {version ? `Version ${version} saved successfully` : 'Saved successfully'}
      </DialogTitle>
      <DialogContent>
        <Typography variant="body1" mb={2}>
          Your document template has been successfully validated and persisted.
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Saved at {savedAt || new Date().toLocaleString()}
        </Typography>
      </DialogContent>
      <DialogActions sx={{ p: 3, pt: 0, display: 'flex', gap: 1, flexDirection: 'column', alignItems: 'stretch' }}>
        <Button
          variant="contained"
          startIcon={<EditIcon />}
          onClick={onClose}
          fullWidth
        >
          Continue Editing
        </Button>
        <Button
          variant="outlined"
          startIcon={<HistoryIcon />}
          onClick={onViewHistory}
          fullWidth
        >
          View History
        </Button>
        <Button
          variant="outlined"
          startIcon={<DownloadIcon />}
          onClick={() => { onExport?.(); onClose(); }}
          fullWidth
        >
          Export Response JSON
        </Button>
      </DialogActions>
    </Dialog>
  );
};
