import axios from 'axios';

const API_URL = '/api';
const client = axios.create({ baseURL: API_URL });

export const dashboardApi = {
  getDashboard: () => client.get('/dashboard').then(r => r.data)
};

export const employeesApi = {
  getEmployees: (params?: any) => client.get('/employees', { params }).then(r => r.data),
  getEmployeeDetail: (id: string) => client.get(`/employees/${id}`).then(r => r.data)
};

export const exceptionsApi = {
  getExceptions: () => client.get('/exceptions').then(r => r.data)
};

export const interventionsApi = {
  getInterventions: () => client.get('/interventions').then(r => r.data)
};