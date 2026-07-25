import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./auth/AuthContext";
import LoginPage from "./pages/LoginPage";
import SignupPage from "./pages/SignupPage";
import DashboardPage from "./pages/DashboardPage";
import ProjectsPage from "./pages/ProjectsPage";
import ProjectDetailPage from "./pages/ProjectDetailPage";
import PlanningPage from "./pages/PlanningPage";
import DesignPage from "./pages/DesignPage";
import SecurityReviewsPage from "./pages/SecurityReviewsPage";
import DevelopmentPlansPage from "./pages/DevelopmentPlansPage";
import CodeReviewsPage from "./pages/CodeReviewsPage";
import TestPlansPage from "./pages/TestPlansPage";
import SecurityTestPlansPage from "./pages/SecurityTestPlansPage";
import DeploymentReadinessPage from "./pages/DeploymentReadinessPage";
import OrchestrationPage from "./pages/OrchestrationPage";
import AgentExecutionPage from "./pages/AgentExecutionPage";
import AgentExecutionObservabilityPage from "./pages/AgentExecutionObservabilityPage";
import PolicyPage from "./pages/PolicyPage";
import ReleaseGovernancePage from "./pages/ReleaseGovernancePage";
import DeploymentExecutionPage from "./pages/DeploymentExecutionPage";
import OperationsDashboardPage from "./pages/OperationsDashboardPage";
import HardeningPage from "./pages/HardeningPage";
import ProtectedRoute from "./routes/ProtectedRoute";

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/signup" element={<SignupPage />} />
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <DashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects"
            element={
              <ProtectedRoute>
                <ProjectsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId"
            element={
              <ProtectedRoute>
                <ProjectDetailPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/planning"
            element={
              <ProtectedRoute>
                <PlanningPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/design"
            element={
              <ProtectedRoute>
                <DesignPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/security-reviews"
            element={
              <ProtectedRoute>
                <SecurityReviewsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/development-plans"
            element={
              <ProtectedRoute>
                <DevelopmentPlansPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/code-reviews"
            element={
              <ProtectedRoute>
                <CodeReviewsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/test-plans"
            element={
              <ProtectedRoute>
                <TestPlansPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/security-test-plans"
            element={
              <ProtectedRoute>
                <SecurityTestPlansPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/deployment-readiness"
            element={
              <ProtectedRoute>
                <DeploymentReadinessPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/orchestration"
            element={
              <ProtectedRoute>
                <OrchestrationPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/agent-execution"
            element={
              <ProtectedRoute>
                <AgentExecutionPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/agent-execution/observability"
            element={
              <ProtectedRoute>
                <AgentExecutionObservabilityPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/policy"
            element={
              <ProtectedRoute>
                <PolicyPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/release-governance"
            element={
              <ProtectedRoute>
                <ReleaseGovernancePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/deployment-execution-gov"
            element={
              <ProtectedRoute>
                <DeploymentExecutionPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/operations-dashboard"
            element={
              <ProtectedRoute>
                <OperationsDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects/:projectId/hardening"
            element={
              <ProtectedRoute>
                <HardeningPage />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App
