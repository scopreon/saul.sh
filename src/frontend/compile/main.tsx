import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import './index.css';
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import { App as TFLApp } from './tfl/App.tsx';
import { App as HomeApp } from './home/App.tsx';
import { App as ProjectsApp } from './projects/App.tsx';
import { App as CVApp } from './cv/App.tsx';
import { App as NotFoundApp } from './notfound/App.tsx';
import { Telemetry } from './telemetry.tsx';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <Telemetry />

      {/* Navigation */}
      <nav>
        <NavLink to="/">Home</NavLink>
        <NavLink to="/cv">CV</NavLink>
        <NavLink to="/projects">Projects</NavLink>
        <NavLink to="/tfl">TFL</NavLink>
      </nav>

      {/* Routes */}
      <Routes>
        <Route path="/" element={<HomeApp />} />
        <Route path="/cv" element={<CVApp />} />
        <Route path="/projects" element={<ProjectsApp />} />
        <Route path="/tfl" element={<TFLApp />} />
        <Route path="*" element={<NotFoundApp />} />
      </Routes>
    </BrowserRouter>
  </StrictMode>
);
