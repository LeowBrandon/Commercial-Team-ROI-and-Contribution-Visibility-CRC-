import React, { useEffect, useState } from 'react';
import {
  Box, CircularProgress, Typography, Card, CardContent, Divider,
  Alert, List, ListItem, ListItemIcon, ListItemText, Chip, Button,
  LinearProgress, Grid, Paper
} from '@mui/material';
import { useParams } from 'react-router-dom';
import WarningIcon from '@mui/icons-material/Warning';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import ErrorIcon from '@mui/icons-material/Error';
import { employeesApi } from '../api/client';
import { EmployeeDetail } from '../types';

const ContributionROIView: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [employee, setEmployee] = useState<EmployeeDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (id) {
      fetchEmployee(id);
    }
  }, [id]);

  const fetchEmployee = async (empId: string) => {
    try {
      const result = await employeesApi.getEmployeeDetail(empId);
      setEmployee(result);
    } catch (error) {
      console.error('Failed to fetch employee detail', error);
    } finally {
      setLoading(false);
    }
  };

  const getScoreColor = (roi: number) => {
    if (roi >= 200) return '#388e3c';
    if (roi >= 80) return '#f57c00';
    return '#d32f2f';
  };

  if (loading) return <CircularProgress />;
  if (!employee) return <Alert severity="error">Employee not found</Alert>;

  return (
    <Box>
      <Typography variant="h4" gutterBottom>Employee Contribution Analytics</Typography>

      <Grid container spacing={3}>
        {/* Left: Basic Info */}
        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="h6">Employee Information</Typography>
              <Divider sx={{ my: 2 }} />
              <Typography><strong>Name:</strong> {employee.name}</Typography>
              <Typography><strong>Department:</strong> {employee.department}</Typography>
              <Typography><strong>Role:</strong> {employee.role}</Typography>
              <Typography><strong>Compensation:</strong> {employee.compensation_type}</Typography>
              <Typography sx={{ mt: 2 }}><strong>Revenue:</strong> RM {employee.revenue_attributed.toLocaleString()}</Typography>
              <Typography><strong>NGP Margin:</strong> {employee.ngp_percentage}%</Typography>
              <Typography><strong>EBITDA Contribution:</strong> RM {employee.ebitda_contribution.toLocaleString()}</Typography>
              <Typography><strong>Collection Rate:</strong> {employee.collection_percentage}%</Typography>
            </CardContent>
          </Card>
        </Grid>

        {/* Center: ROI & Breakdown */}
        <Grid item xs={12} md={4}>
          <Card>
            <CardContent sx={{ textAlign: 'center' }}>
              <Typography variant="h6" gutterBottom>Contribution ROI</Typography>
              <Box sx={{ position: 'relative', display: 'inline-flex', mt: 2 }}>
                <CircularProgress
                  variant="determinate"
                  value={Math.min(employee.contribution_roi, 100)}
                  size={120}
                  thickness={5}
                  style={{ color: getScoreColor(employee.contribution_roi) }}
                />
                <Box
                  sx={{
                    position: 'absolute',
                    top: 0, bottom: 0, left: 0, right: 0,
                    display: 'flex', alignItems: 'center', justifyContent: 'center'
                  }}
                >
                  <Typography variant="h4" component="div" color="textSecondary">
                    {employee.contribution_roi}%
                  </Typography>
                </Box>
              </Box>
              <Divider sx={{ my: 2 }} />
              <Typography variant="h6" gutterBottom>Component Breakdown</Typography>
              <Box sx={{ mb: 2 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Typography variant="body2">Revenue Quality</Typography>
                  <Typography variant="body2" fontWeight={600}>{employee.revenue_attributed}</Typography>
                </Box>
                <LinearProgress variant="determinate" value={80} sx={{ mt: 0.5, height: 6, borderRadius: 3 }} />
              </Box>
              <Box sx={{ mb: 2 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Typography variant="body2">NGP Margin</Typography>
                  <Typography variant="body2" fontWeight={600}>{employee.ngp_percentage}%</Typography>
                </Box>
                <LinearProgress variant="determinate" value={employee.ngp_percentage} sx={{ mt: 0.5, height: 6, borderRadius: 3 }} />
              </Box>
              <Box sx={{ mb: 2 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Typography variant="body2">Cost Efficiency</Typography>
                  <Typography variant="body2" fontWeight={600}>RM {employee.total_cost}</Typography>
                </Box>
                <LinearProgress variant="determinate" value={60} sx={{ mt: 0.5, height: 6, borderRadius: 3 }} />
              </Box>
              <Box>
                <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Typography variant="body2">Collections</Typography>
                  <Typography variant="body2" fontWeight={600}>{employee.collection_percentage}%</Typography>
                </Box>
                <LinearProgress variant="determinate" value={employee.collection_percentage} sx={{ mt: 0.5, height: 6, borderRadius: 3 }} />
              </Box>
            </CardContent>
          </Card>
        </Grid>

        {/* Right: Risk Factors & Intervention */}
        <Grid item xs={12} md={4}>
          <Card sx={{ mb: 3 }}>
            <CardContent>
              <Typography variant="h6" gutterBottom>Risk Factors</Typography>
              <List dense>
                {employee.risk_factors.map((risk, index) => (
                  <ListItem key={index}>
                    <ListItemIcon sx={{ minWidth: 36 }}>
                      {employee.risk_level === 'RED' ? (
                        <ErrorIcon color="error" fontSize="small" />
                      ) : (
                        <WarningIcon color="warning" fontSize="small" />
                      )}
                    </ListItemIcon>
                    <ListItemText primary={risk} />
                  </ListItem>
                ))}
                {employee.risk_factors.length === 0 && (
                  <Alert severity="success" icon={<CheckCircleIcon />}>
                    No risk factors identified
                  </Alert>
                )}
              </List>
            </CardContent>
          </Card>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>Recommended Intervention</Typography>
              <Alert
                severity={employee.risk_level === 'RED' ? 'error' : employee.risk_level === 'AMBER' ? 'warning' : 'success'}
                sx={{ whiteSpace: 'pre-wrap' }}
              >
                {employee.recommended_intervention}
              </Alert>
              <Box sx={{ mt: 2, display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                <Button size="small" variant="contained" color="primary">Assign</Button>
                <Button size="small" variant="outlined" color="secondary">Escalate</Button>
                <Button size="small" variant="outlined" color="error">Release</Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default ContributionROIView;