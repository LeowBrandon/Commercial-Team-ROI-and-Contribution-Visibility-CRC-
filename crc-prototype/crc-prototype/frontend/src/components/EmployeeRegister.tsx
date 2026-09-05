import React, { useEffect, useState } from 'react';
import {
  Box, Table, TableBody, TableCell, TableContainer, TableHead,
  TableRow, Paper, Chip, TextField, MenuItem, CircularProgress,
  Alert, Typography, TablePagination
} from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { employeesApi } from '../api/client';
import { Employee } from '../types';

const EmployeeRegister: React.FC = () => {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [loading, setLoading] = useState(true);
  const [department, setDepartment] = useState('');
  const [risk, setRisk] = useState('');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(10);
  const navigate = useNavigate();

  useEffect(() => {
    fetchEmployees();
  }, [department, risk, search]);

  const fetchEmployees = async () => {
    setLoading(true);
    try {
      const params: any = {};
      if (department) params.department = department;
      if (risk) params.risk = risk;
      if (search) params.search = search;
      const result = await employeesApi.getEmployees(params);
      setEmployees(result);
    } catch (error) {
      console.error('Failed to fetch employees', error);
    } finally {
      setLoading(false);
    }
  };

  const getRiskChip = (level: string) => {
    switch (level) {
      case 'RED': return <Chip label="RED" color="error" size="small" />;
      case 'AMBER': return <Chip label="AMBER" color="warning" size="small" />;
      default: return <Chip label="GREEN" color="success" size="small" />;
    }
  };

  const getROIColor = (roi: number) => {
    if (roi >= 200) return 'success.main';
    if (roi >= 80) return 'warning.main';
    return 'error.main';
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>Employee Contribution Register</Typography>
      <Typography variant="body2" color="textSecondary" gutterBottom>
        Unified view of all commercial employees
      </Typography>

      <Box sx={{ display: 'flex', gap: 2, mt: 2, mb: 3, flexWrap: 'wrap' }}>
        <TextField
          select label="Department"
          value={department}
          onChange={e => setDepartment(e.target.value)}
          size="small"
          sx={{ minWidth: 150 }}
        >
          <MenuItem value="">All Departments</MenuItem>
          <MenuItem value="Enterprise Sales">Enterprise Sales</MenuItem>
          <MenuItem value="SME Sales">SME Sales</MenuItem>
          <MenuItem value="Consulting">Consulting</MenuItem>
        </TextField>
        <TextField
          select label="Risk"
          value={risk}
          onChange={e => setRisk(e.target.value)}
          size="small"
          sx={{ minWidth: 130 }}
        >
          <MenuItem value="">All Risks</MenuItem>
          <MenuItem value="RED">RED</MenuItem>
          <MenuItem value="AMBER">AMBER</MenuItem>
          <MenuItem value="GREEN">GREEN</MenuItem>
        </TextField>
        <TextField
          label="Search"
          value={search}
          onChange={e => setSearch(e.target.value)}
          size="small"
          placeholder="Search name, department..."
          sx={{ minWidth: 250 }}
        />
      </Box>

      {loading ? (
        <CircularProgress />
      ) : (
        <>
          <TableContainer component={Paper}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Name</TableCell>
                  <TableCell>Department</TableCell>
                  <TableCell>Revenue</TableCell>
                  <TableCell>NGP%</TableCell>
                  <TableCell>Total Cost</TableCell>
                  <TableCell>Net Contribution</TableCell>
                  <TableCell>ROI</TableCell>
                  <TableCell>Risk</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {employees.slice(page * rowsPerPage, page * rowsPerPage + rowsPerPage).map((emp) => (
                  <TableRow
                    key={emp.employee_id}
                    hover
                    onClick={() => navigate(`/employees/${emp.employee_id}`)}
                    sx={{ cursor: 'pointer' }}
                  >
                    <TableCell>{emp.name}</TableCell>
                    <TableCell>{emp.department}</TableCell>
                    <TableCell>RM {emp.revenue_attributed.toLocaleString()}</TableCell>
                    <TableCell>{emp.ngp_percentage}%</TableCell>
                    <TableCell>RM {emp.total_cost.toLocaleString()}</TableCell>
                    <TableCell>RM {emp.net_contribution.toLocaleString()}</TableCell>
                    <TableCell>
                      <Typography fontWeight={600} color={getROIColor(emp.contribution_roi)}>
                        {emp.contribution_roi}%
                      </Typography>
                    </TableCell>
                    <TableCell>{getRiskChip(emp.risk_level)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            <TablePagination
              component="div"
              count={employees.length}
              page={page}
              onPageChange={(_, newPage) => setPage(newPage)}
              rowsPerPage={rowsPerPage}
              onRowsPerPageChange={(e) => setRowsPerPage(parseInt(e.target.value, 10))}
            />
          </TableContainer>
        </>
      )}
    </Box>
  );
};

export default EmployeeRegister;