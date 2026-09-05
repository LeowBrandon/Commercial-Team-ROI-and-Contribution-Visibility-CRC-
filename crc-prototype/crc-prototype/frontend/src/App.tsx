import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Dashboard from './components/Dashboard';
import EmployeeRegister from './components/EmployeeRegister';
import ContributionROIView from './components/ContributionROIView';
import InterventionWorkbench from './components/InterventionWorkbench';
import ExceptionCenter from './components/ExceptionCenter';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/employees" element={<EmployeeRegister />} />
        <Route path="/employees/:id" element={<ContributionROIView />} />
        <Route path="/interventions" element={<InterventionWorkbench />} />
        <Route path="/exceptions" element={<ExceptionCenter />} />
      </Routes>
    </BrowserRouter>
  );
}
export default App;