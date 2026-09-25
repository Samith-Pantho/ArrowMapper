import React, { useState } from 'react';
import {
  List, ListItem, ListItemText, Typography, Box, Chip,
  IconButton, Tooltip, Menu, MenuItem, ListItemIcon,
} from '@mui/material';
import {
  MoreVert as MoreVertIcon,
  Download as DownloadIcon,
  ContentCopy as CopyIcon,
  CompareArrows as CompareIcon,
} from '@mui/icons-material';
import { maskName } from '../../utils/maskName';
import { parseModuleVersions } from '../../utils/parseModuleVersions';

export const VersionHistorySidebar = ({
  versions = [],
  selectedVersionId,
  onVersionSelect,
  onCompareVersion,
  onDownloadVersion,
  onCopyVersion,
}) => {
  const [menuAnchor, setMenuAnchor] = useState(null);
  const [menuVersionId, setMenuVersionId] = useState(null);

  const handleMenuOpen = (e, versionId) => {
    e.stopPropagation();
    setMenuAnchor(e.currentTarget);
    setMenuVersionId(versionId);
  };

  const handleMenuClose = () => {
    setMenuAnchor(null);
    setMenuVersionId(null);
  };

  const handleAction = (fn) => {
    fn?.(menuVersionId);
    handleMenuClose();
  };

  return (
    <>
      <List>
        {versions.map((version, index) => {
          const active = selectedVersionId
            ? selectedVersionId === version.document_history_id
            : index === 0;
          const ontologyModules = parseModuleVersions(version.ontology_version);
          return (
            <ListItem
              key={version.document_history_id}
              button
              onClick={() => onVersionSelect?.(version.document_history_id)}
              sx={{
                borderBottom: '1px solid #f1f5f9',
                bgcolor: active ? '#f8fafc' : 'transparent',
                borderLeft: active ? '4px solid #4f46e5' : '4px solid transparent',
                mb: 1,
              }}
            >
              <ListItemText
                primary={
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <Typography variant="subtitle2" fontWeight={active ? 'bold' : 'normal'}>
                      v{version.version}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {new Date(version.created_dt).toLocaleDateString()}
                    </Typography>
                  </Box>
                }
                secondaryTypographyProps={{ component: 'div' }}
                secondary={
                  <Box sx={{ mt: 0.5 }}>
                    <Typography variant="caption" display="block">
                      {maskName(version.author_name)} • {version.company_name}
                    </Typography>
                    <Box sx={{ mt: 0.5, display: 'flex', gap: 0.5, flexWrap: 'wrap', alignItems: 'center' }}>
                      {ontologyModules.length > 0 ? (
                        ontologyModules.map(({ name, version: moduleVersion }) => (
                          <Chip
                            key={name}
                            size="small"
                            label={`${name} ${moduleVersion}`}
                            sx={{ fontSize: '0.65rem', height: '20px' }}
                          />
                        ))
                      ) : version.ontology_version && (
                        <Chip size="small" label={version.ontology_version} sx={{ fontSize: '0.65rem', height: '20px' }} />
                      )}
                    </Box>
                  </Box>
                }
              />
              <Tooltip title="More options">
                <IconButton
                  size="small"
                  edge="end"
                  onClick={(e) => handleMenuOpen(e, version.document_history_id)}
                >
                  <MoreVertIcon fontSize="small" />
                </IconButton>
              </Tooltip>
            </ListItem>
          );
        })}
      </List>

      <Menu
        anchorEl={menuAnchor}
        open={Boolean(menuAnchor)}
        onClose={handleMenuClose}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        transformOrigin={{ vertical: 'top', horizontal: 'right' }}
      >
        <MenuItem onClick={() => handleAction(onDownloadVersion)}>
          <ListItemIcon><DownloadIcon fontSize="small" /></ListItemIcon>
          Download
        </MenuItem>
        <MenuItem onClick={() => handleAction(onCopyVersion)}>
          <ListItemIcon><CopyIcon fontSize="small" /></ListItemIcon>
          Copy
        </MenuItem>
        <MenuItem onClick={() => handleAction(onCompareVersion)}>
          <ListItemIcon><CompareIcon fontSize="small" /></ListItemIcon>
          Compare
        </MenuItem>
      </Menu>
    </>
  );
};
