import React, { useState, useEffect } from 'react';
import { Box, Autocomplete, TextField, CircularProgress } from '@mui/material';
import { ontologyAPI } from '../../api/client';
import { useOntologyCache } from '../../store';

export const CascadingDropdowns = ({ pcaClass, setPcaClass, excludedClassUris = [], disabled = false }) => {
  const [options, setOptions] = useState([]);
  const [loading, setLoading] = useState(false);
  const getOrFetch = useOntologyCache((state) => state.getOrFetch);

  useEffect(() => {
    setLoading(true);
    getOrFetch('pca_mapped_classes_with_labels', async () => {
      const res = await ontologyAPI.getMappedClassesWithLabels();
      return res.data.mapped_classes || [];
    })
      .then((data) => setOptions(data))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [getOrFetch]);

  const excludedSet = new Set(excludedClassUris);
  const filteredOptions = options.filter(
    (opt) => !excludedSet.has(opt.classUri) || opt.classUri === pcaClass?.classUri,
  );

  return (
    <Box sx={{ mb: 4, width: '100%' }}>
      <Autocomplete
        fullWidth
        options={filteredOptions}
        getOptionLabel={(option) =>
          typeof option === 'string' ? option : option.classLabel || option.classUri || ''
        }
        isOptionEqualToValue={(option, value) =>
          option.classUri === (value?.classUri ?? value)
        }
        value={pcaClass || null}
        onChange={(_, val) => setPcaClass(val)}
        loading={loading}
        disabled={disabled}
        renderInput={(params) => (
          <TextField
            {...params}
            label="PCA RDL Class"
            variant="outlined"
            size="small"
            InputProps={{
              ...params.InputProps,
              endAdornment: (
                <>
                  {loading ? <CircularProgress color="inherit" size={20} /> : null}
                  {params.InputProps.endAdornment}
                </>
              ),
            }}
          />
        )}
      />
    </Box>
  );
};
