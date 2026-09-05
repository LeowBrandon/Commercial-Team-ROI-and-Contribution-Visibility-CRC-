import React, { useEffect, useState } from 'react';
import {
  Box, Typography, List, ListItem, ListItemText, ListItemIcon,
  Chip, CircularProgress, Alert, Paper, Button, Dialog, DialogTitle,
  DialogContent, DialogActions, TextField, Badge
} from '@mui/material';
import AssignmentIcon from '@mui/icons-material/Assignment';
import EscalatorWarningIcon from '@mui/icons-material/EscalatorWarning';
import ErrorIcon from '@mui/icons-material/Error';
import WarningIcon from '@mui/icons-material/Warning';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import { interventionsApi } from '../api/client';
import { Intervention } from '../types';

const InterventionWorkbench: React.FC = () => {
  const [interventions, setInterventions] = useState<Intervention[]>([]);
  const [loading, setLoading] = useState(true);
  const [openDialog, setOpenDialog] = useState(false);
  const [selectedAction, setSelectedAction] = useState('');
  const [selectedEmployee, setSelectedEmployee] = useState<Intervention | null>(null);
  const [notes, setNotes] = useState('');

  useEffect(() => {
    fetchInterventions();
  }, []);

  const fetchInterventions = async () => {
    try {
      const result = await interventionsApi.getInterventions();
      setInterventions(result);
    } catch (error) {
      console.error('Failed to fetch interventions', error);
    } finally {
      setLoading(false);
    }
  };

  const handleAction = (emp: Intervention, action: string) => {
    setSelectedEmployee(emp);
    setSelectedAction(action);
    setNotes('');
    setOpenDialog(true);
  };

  const confirmAction = async () => {
    if (selectedEmployee) {
      // In a real implementation, we would call the API to record the action
      // await employeesApi.updateIntervention(selectedEmployee.employee_id, selectedAction, notes);
      setOpenDialog(false);
      // Refresh list
      fetchInterventions();
    }
  };

  const getRiskIcon = (level: string) => {
    switch (level) {
      case 'RED': return <ErrorIcon color="error" />;
      case 'AMBER': return <WarningIcon color="warning" />;
      default: return <CheckCircleIcon color="success" />;
    }
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>Intervention Workbench</Typography>
      <Typography variant="body2" color="textSecondary" gutterBottom>
        Employees requiring action, with recommended interventions
      </Typography>

      <Paper sx={{ mt: 3, p: 2 }}>
        <Typography variant="h6" gutterBottom>Employee Intervention List</Typography>
        <Typography variant="body2" color="error" sx={{ mb: 2 }}>
          {interventions.length} intervention{interventions.length !== 1 ? 's' : ''} required
        </Typography>

        {loading ? (
          <CircularProgress />
        ) : (
          <List>
            {interventions.map((item, index) => (
              <ListItem
                key={item.employee_id}
                sx={{
                  borderLeft: 4,
                  borderColor: item.risk_level === 'RED' ? 'error.main' : 'warning.main',
                  mb: 1,
                  borderRadius: 1,
                  bgcolor: 'background.paper',
                  boxShadow: 1,
                }}
              >
                <ListItemIcon>
                  <Badge badgeContent={index + 1} color="primary">
                    {getRiskIcon(item.risk_level)}
                  </Badge>
                </ListItemIcon>
                <ListItemText
                  primary={
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Typography fontWeight={600}>{item.name}</Typography>
                      <Chip label={item.risk_level} size="small" color={item.risk_level === 'RED' ? 'error' : 'warning'} />
                      <Chip label={`ROI ${item.roi}%`} size="small" variant="outlined" />
                    </Box>
                  }
                  secondary={
                    <Box sx={{ mt: 1 }}>
                      <Typography variant="body2">
                        <strong>Risk Type:</strong> {item.risk_factors.join('; ')}
                      </Typography>
                      <Typography variant="body2" color="primary">
                        <strong>Recommended:</strong> {item.recommended_intervention}
                      </Typography>
                    </Box>
                  }
                />
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1, minWidth: 140 }}>
                  <Button
                    size="small"
                    variant="contained"
                    color="primary"
                    startIcon={<AssignmentIcon />}
                    onClick={() => handleAction(item, 'FOLLOW_UP')}
                  >
                    Assign
                  </Button>
                  <Button
                    size="small"
                    variant="outlined"
                    color="secondary"
                    startIcon={<EscalatorWarningIcon />}
                    onClick={() => handleAction(item, 'ESCALATE')}
                  >
                    Escalate
                  </Button>
                  <Button
                    size="small"
                    variant="outlined"
                    color="error"
                    onClick={() => handleAction(item, 'RELEASE')}
                  >
                    Release
                  </Button>
                </Box>
              </ListItem>
            ))}
            {interventions.length === 0 && (
              <Alert severity="success">No interventions required at this time</Alert>
            )}
          </List>
        )}
      </Paper>

      {/* Action Confirmation Dialog */}
      <Dialog open={openDialog} onClose={() => setOpenDialog(false)} maxWidth="sm" fullWidth>
        <DialogTitle>
          {selectedAction === 'RELEASE' ? 'Release Employee' : selectedAction === 'ESCALATE' ? 'Escalate Case' : 'Assign & Follow Up'}
        </DialogTitle>
        <DialogContent>
          <Typography variant="body2" sx={{ mb: 2 }}>
            {selectedEmployee && (
              <>
                <strong>Employee:</strong> {selectedEmployee.name}<br />
                <strong>Risk Level:</strong> {selectedEmployee.risk_level}
              </>
            )}
          </Typography>
          <TextField
            fullWidth
            multiline
            rows={3}
            label="Notes"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Add comments for the record..."
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenDialog(false)}>Cancel</Button>
          <Button
            onClick={confirmAction}
            variant="contained"
            color={selectedAction === 'RELEASE' ? 'error' : 'primary'}
          >
            Confirm {selectedAction}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default InterventionWorkbench;