import React, { useEffect, useState } from 'react';
import {
  Box, Typography, Paper, List, ListItem, ListItemText, Chip,
  CircularProgress, Alert, Badge
} from '@mui/material';
import { exceptionsApi } from '../api/client';
import { Exception } from '../types';

const ExceptionCenter: React.FC = () => {
  const [data, setData] = useState<{
    critical: Exception[];
    warning: Exception[];
    on_track: Exception[];
  } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchExceptions();
  }, []);

  const fetchExceptions = async () => {
    try {
      const result = await exceptionsApi.getExceptions();
      setData(result);
    } catch (error) {
      console.error('Failed to fetch exceptions', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <CircularProgress />;
  if (!data) return <Alert severity="error">Failed to load exceptions</Alert>;

  return (
    <Box>
      <Typography variant="h4" gutterBottom>Exception Center</Typography>
      <Typography variant="body2" color="textSecondary" gutterBottom>
        Only showing employees that require attention
      </Typography>

      <Box sx={{ mt: 3 }}>
        {/* Critical Section */}
        <Typography variant="h6" color="error" gutterBottom>
          <Badge badgeContent={data.critical.length} color="error">CRITICAL</Badge>
        </Typography>
        <Paper sx={{ mb: 3, borderLeft: 4, borderColor: 'error.main' }}>
          <List dense>
            {data.critical.map((item, idx) => (
              <ListItem key={idx} divider>
                <ListItemText
                  primary={
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Typography fontWeight={600}>{item.name}</Typography>
                    </Box>
                  }
                  secondary={item.issue}
                />
              </ListItem>
            ))}
            {data.critical.length === 0 && (
              <ListItem><ListItemText primary="No critical exceptions" /></ListItem>
            )}
          </List>
        </Paper>

        {/* Warning Section */}
        <Typography variant="h6" color="warning.main" gutterBottom>
          <Badge badgeContent={data.warning.length} color="warning">WARNING</Badge>
        </Typography>
        <Paper sx={{ mb: 3, borderLeft: 4, borderColor: 'warning.main' }}>
          <List dense>
            {data.warning.map((item, idx) => (
              <ListItem key={idx} divider>
                <ListItemText
                  primary={
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Typography fontWeight={600}>{item.name}</Typography>
                    </Box>
                  }
                  secondary={item.issue}
                />
              </ListItem>
            ))}
            {data.warning.length === 0 && (
              <ListItem><ListItemText primary="No warnings" /></ListItem>
            )}
          </List>
        </Paper>

        {/* On Track Section */}
        <Typography variant="h6" color="success.main" gutterBottom>
          <Badge badgeContent={data.on_track.length} color="success">ON TRACK</Badge>
        </Typography>
        <Paper sx={{ borderLeft: 4, borderColor: 'success.main' }}>
          <List dense>
            {data.on_track.map((item, idx) => (
              <ListItem key={idx} divider>
                <ListItemText primary={item.name} />
              </ListItem>
            ))}
            {data.on_track.length === 0 && (
              <ListItem><ListItemText primary="No employees on track" /></ListItem>
            )}
          </List>
        </Paper>
      </Box>
    </Box>
  );
};

export default ExceptionCenter;