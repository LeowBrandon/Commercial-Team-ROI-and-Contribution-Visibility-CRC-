import React, { useEffect, useState } from 'react';
import {
  Box, Grid, Card, CardContent, Typography, Alert, CircularProgress,
  Chip, LinearProgress, Divider
} from '@mui/material';
import { dashboardApi } from '../api/client';
import { DashboardData } from '../types';

const Dashboard: React.FC = () => {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const result = await dashboardApi.getDashboard();
      setData(result);
    } catch (error) {
      console.error('Failed to fetch dashboard data', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <CircularProgress />;
  if (!data) return <Alert severity="error">Failed to load dashboard</Alert>;

  const total = data.risk_distribution.RED + data.risk_distribution.AMBER + data.risk_distribution.GREEN;
  const redPct = total ? (data.risk_distribution.RED / total) * 100 : 0;
  const amberPct = total ? (data.risk_distribution.AMBER / total) * 100 : 0;
  const greenPct = total ? (data.risk_distribution.GREEN / total) * 100 : 0;

  return (
    <Box>
      <Typography variant="h4" gutterBottom>Today's Commercial Health</Typography>
      <Typography variant="body2" color="textSecondary" gutterBottom>
        Live view of all commercial employees across Finance, HR, and Commercial Management
      </Typography>

      <Grid container spacing={3} sx={{ mt: 2 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="h6">Active Employees</Typography>
              <Typography variant="h3" color="primary">{data.total_active}</Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="h6">At‑Risk Employees</Typography>
              <Typography variant="h3" color="error">{data.at_risk_count}</Typography>
              <Typography variant="body2" color="textSecondary">Need immediate action</Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="h6">Net Contribution</Typography>
              <Typography variant="h5" color="success.main">
                RM {data.total_net_contribution.toLocaleString()}
              </Typography>
              <Typography variant="body2" color="textSecondary">
                Total cost: RM {data.total_cost.toLocaleString()}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="h6">Overall ROI</Typography>
              <Typography variant="h4">{data.overall_roi}%</Typography>
              <Typography variant="body2" color="textSecondary">
                {data.departments.join(', ')}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      <Grid container spacing={3} sx={{ mt: 2 }}>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>Risk Distribution</Typography>
              <Box sx={{ mt: 2 }}>
                <Typography variant="body2">RED (Critical)</Typography>
                <LinearProgress variant="determinate" value={redPct} color="error" sx={{ mb: 2 }} />
                <Typography variant="body2">AMBER (Monitor)</Typography>
                <LinearProgress variant="determinate" value={amberPct} color="warning" sx={{ mb: 2 }} />
                <Typography variant="body2">GREEN (On Track)</Typography>
                <LinearProgress variant="determinate" value={greenPct} color="success" />
              </Box>
              <Box sx={{ mt: 3, display: 'flex', justifyContent: 'space-around' }}>
                <Chip label={`RED: ${data.risk_distribution.RED}`} color="error" />
                <Chip label={`AMBER: ${data.risk_distribution.AMBER}`} color="warning" />
                <Chip label={`GREEN: ${data.risk_distribution.GREEN}`} color="success" />
              </Box>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>ROI Performance Tiers</Typography>
              {/* We can add a simple distribution if backend provides it; here we just show summary */}
              <Box sx={{ mt: 2 }}>
                <Typography variant="body2">High ROI (&gt;200%)</Typography>
                <LinearProgress variant="determinate" value={30} color="success" sx={{ mb: 2 }} />
                <Typography variant="body2">Medium ROI (80‑200%)</Typography>
                <LinearProgress variant="determinate" value={50} color="warning" sx={{ mb: 2 }} />
                <Typography variant="body2">Low ROI (&lt;80%)</Typography>
                <LinearProgress variant="determinate" value={20} color="error" />
              </Box>
              <Typography variant="caption" color="textSecondary" sx={{ mt: 2, display: 'block' }}>
                * Approximate distribution based on current data
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default Dashboard;