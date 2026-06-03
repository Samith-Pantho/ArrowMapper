import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuthStore } from '../store';
import { authAPI } from '../api/client';
import {
  Box, Container, Typography, TextField, Button, Paper, Alert,
  CircularProgress, Tabs, Tab, InputAdornment, IconButton,
  MenuItem, Select, FormControl, InputLabel, FormHelperText, Link, Divider
} from '@mui/material';
import {
  Visibility, VisibilityOff,
  HubOutlined as LogoIcon,
  PersonAddOutlined as SignUpIcon,
  LoginOutlined as LoginIcon
} from '@mui/icons-material';

function TabPanel({ children, value, index }) {
  return value === index ? <Box sx={{ mt: 3 }}>{children}</Box> : null;
}

export const LoginPage = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const login = useAuthStore((state) => state.login);
  const isLoading = useAuthStore((state) => state.isLoading);
  const error = useAuthStore((state) => state.error);

  const [tab, setTab] = useState(0);

  // --- Sign In state ---
  const [siEmail, setSiEmail] = useState('');
  const [siPassword, setSiPassword] = useState('');
  const [siShowPass, setSiShowPass] = useState(false);

  // --- Sign Up state ---
  const [suEmail, setSuEmail] = useState('');
  const [suPassword, setSuPassword] = useState('');
  const [suFullName, setSuFullName] = useState('');
  const [suCompanyId, setSuCompanyId] = useState('');
  const [suShowPass, setSuShowPass] = useState(false);
  const [companies, setCompanies] = useState([]);
  const [suError, setSuError] = useState('');
  const [suLoading, setSuLoading] = useState(false);

  // Fetch companies for sign-up dropdown
  useEffect(() => {
    if (tab === 1) {
      authAPI.getCompaniesPublic()
        .then(res => setCompanies(res.data || []))
        .catch(() => setCompanies([]));
    }
  }, [tab]);

  const handleSignIn = async (e) => {
    e.preventDefault();
    const success = await login(siEmail, siPassword);
    if (success) {
      const from = location.state?.from?.pathname || '/dashboard';
      navigate(from, { replace: true });
    }
  };

  const handleSignUp = async (e) => {
    e.preventDefault();
    setSuError('');
    if (!suCompanyId) { setSuError('Please select a company.'); return; }
    setSuLoading(true);
    try {
      const res = await authAPI.signup(suEmail, suPassword, suFullName, suCompanyId);
      const { access_token, refresh_token, user } = res.data;
      // Hydrate auth store exactly like login does
      useAuthStore.getState().setSession(access_token, refresh_token, user);
      navigate('/dashboard', { replace: true });
    } catch (err) {
      const status = err?.response?.status;
      setSuError(status === 429
        ? 'Too many signup attempts. Please wait a moment and try again.'
        : err.response?.data?.detail || 'Signup failed. Please try again.');
    } finally {
      setSuLoading(false);
    }
  };

  return (
    <Box
      sx={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'linear-gradient(135deg, #0f172a 0%, #1e3a8a 60%, #1d4ed8 100%)',
      }}
    >
      <Container maxWidth="xs">
        {/* Logo + Brand */}
        <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', mb: 3 }}>
          <Box
            sx={{
              width: 56, height: 56, borderRadius: 2,
              bgcolor: 'white', display: 'flex', alignItems: 'center', justifyContent: 'center',
              boxShadow: '0 4px 20px rgba(0,0,0,0.3)', mb: 1.5
            }}
          >
            <LogoIcon sx={{ fontSize: 32, color: 'primary.main' }} />
          </Box>
          <Typography variant="h5" fontWeight={700} color="white">
            Ontology Template Manager
          </Typography>
          <Typography variant="body2" color="rgba(255,255,255,0.65)" mt={0.5}>
            Semantic interoperability framework
          </Typography>
        </Box>

        <Paper
          elevation={8}
          sx={{ borderRadius: 3, overflow: 'hidden', bgcolor: 'background.paper' }}
        >
          {/* Tabs */}
          <Tabs
            value={tab}
            onChange={(_, v) => setTab(v)}
            variant="fullWidth"
            sx={{
              borderBottom: '1px solid',
              borderColor: 'divider',
              '& .MuiTab-root': { fontWeight: 600, py: 1.8 }
            }}
          >
            <Tab icon={<LoginIcon fontSize="small" />} iconPosition="start" label="Sign In" id="tab-signin" />
            <Tab icon={<SignUpIcon fontSize="small" />} iconPosition="start" label="Sign Up" id="tab-signup" />
          </Tabs>

          <Box sx={{ p: 4 }}>
            {/* ─── Sign In Panel ─── */}
            <TabPanel value={tab} index={0}>
              {error && (
                <Alert severity="error" sx={{ mb: 2, borderRadius: 1.5 }}>
                  {error}
                </Alert>
              )}
              <Box component="form" onSubmit={handleSignIn}>
                <TextField
                  id="signin-email"
                  label="Email Address"
                  type="email"
                  fullWidth
                  required
                  autoFocus
                  value={siEmail}
                  onChange={e => setSiEmail(e.target.value)}
                  sx={{ mb: 2 }}
                />
                <TextField
                  id="signin-password"
                  label="Password"
                  type={siShowPass ? 'text' : 'password'}
                  fullWidth
                  required
                  value={siPassword}
                  onChange={e => setSiPassword(e.target.value)}
                  InputProps={{
                    endAdornment: (
                      <InputAdornment position="end">
                        <IconButton onClick={() => setSiShowPass(p => !p)} edge="end" tabIndex={-1}>
                          {siShowPass ? <VisibilityOff /> : <Visibility />}
                        </IconButton>
                      </InputAdornment>
                    )
                  }}
                  sx={{ mb: 3 }}
                />
                <Button
                  id="signin-submit"
                  type="submit"
                  fullWidth
                  variant="contained"
                  size="large"
                  disabled={isLoading}
                  sx={{ height: 48, fontWeight: 700, borderRadius: 1.5 }}
                >
                  {isLoading ? <CircularProgress size={22} color="inherit" /> : 'Sign In'}
                </Button>
              </Box>
              <Divider sx={{ my: 2 }} />
              <Typography variant="body2" color="text.secondary" align="center">
                Don't have an account?{' '}
                <Link component="button" variant="body2" onClick={() => setTab(1)}>
                  Create one here
                </Link>
              </Typography>
            </TabPanel>

            {/* ─── Sign Up Panel ─── */}
            <TabPanel value={tab} index={1}>
              {suError && (
                <Alert severity="error" sx={{ mb: 2, borderRadius: 1.5 }}>
                  {suError}
                </Alert>
              )}
              <Box component="form" onSubmit={handleSignUp}>
                <TextField
                  id="signup-fullname"
                  label="Full Name"
                  fullWidth
                  required
                  autoFocus
                  value={suFullName}
                  onChange={e => setSuFullName(e.target.value)}
                  sx={{ mb: 2 }}
                />
                <TextField
                  id="signup-email"
                  label="Email Address"
                  type="email"
                  fullWidth
                  required
                  value={suEmail}
                  onChange={e => setSuEmail(e.target.value)}
                  sx={{ mb: 2 }}
                />
                <TextField
                  id="signup-password"
                  label="Password"
                  type={suShowPass ? 'text' : 'password'}
                  fullWidth
                  required
                  value={suPassword}
                  onChange={e => setSuPassword(e.target.value)}
                  InputProps={{
                    endAdornment: (
                      <InputAdornment position="end">
                        <IconButton onClick={() => setSuShowPass(p => !p)} edge="end" tabIndex={-1}>
                          {suShowPass ? <VisibilityOff /> : <Visibility />}
                        </IconButton>
                      </InputAdornment>
                    )
                  }}
                  sx={{ mb: 2 }}
                />
                <FormControl fullWidth required sx={{ mb: 3 }}>
                  <InputLabel id="signup-company-label">Company</InputLabel>
                  <Select
                    id="signup-company"
                    labelId="signup-company-label"
                    label="Company"
                    value={suCompanyId}
                    onChange={e => setSuCompanyId(e.target.value)}
                  >
                    {companies.length === 0 && (
                      <MenuItem disabled value="">Loading companies...</MenuItem>
                    )}
                    {companies.map(c => (
                      <MenuItem key={c.company_id} value={c.company_id}>{c.company_name}</MenuItem>
                    ))}
                  </Select>
                  <FormHelperText>Select your registered company</FormHelperText>
                </FormControl>
                <Button
                  id="signup-submit"
                  type="submit"
                  fullWidth
                  variant="contained"
                  size="large"
                  disabled={suLoading}
                  sx={{ height: 48, fontWeight: 700, borderRadius: 1.5 }}
                >
                  {suLoading ? <CircularProgress size={22} color="inherit" /> : 'Create Account'}
                </Button>
              </Box>
              <Divider sx={{ my: 2 }} />
              <Typography variant="body2" color="text.secondary" align="center">
                Already have an account?{' '}
                <Link component="button" variant="body2" onClick={() => setTab(0)}>
                  Sign in here
                </Link>
              </Typography>
            </TabPanel>
          </Box>
        </Paper>

        <Typography variant="caption" color="rgba(255,255,255,0.4)" display="block" align="center" mt={2}>
          ArrowMapper v1.0 · Semantic Contract Management
        </Typography>
      </Container>
    </Box>
  );
};
