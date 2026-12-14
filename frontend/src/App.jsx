import React, { useState } from "react";
import { BarChart3, UploadCloud, Users, MessageSquare } from "lucide-react";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { BrandLayout } from "./components/BrandLayout";
import { LoginPage } from "./pages/LoginPage";
import { PrivacyNoticePage } from "./pages/PrivacyNoticePage";
import { StudentChatPage } from "./pages/StudentChatPage";
import { MentorDashboardPage } from "./pages/MentorDashboardPage";
import { FacultyHeatmapPage } from "./pages/FacultyHeatmapPage";
import { FacultyUploadPage } from "./pages/FacultyUploadPage";

function MainRouter() {
  const { user, loading } = useAuth();
  const [facultyTab, setFacultyTab] = useState("heatmap");

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 text-sm text-slate-500">
        Loading NalVazhi...
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  if (user.role === "student") {
    if (!user.privacy_acknowledged) {
      return <PrivacyNoticePage />;
    }
    return (
      <BrandLayout
        navItems={[{ id: "guru", label: "NalVazhi Guru", icon: MessageSquare }]}
        activeTab="guru"
        onTabChange={() => {}}
      >
        <StudentChatPage />
      </BrandLayout>
    );
  }

  if (user.role === "mentor") {
    return (
      <BrandLayout
        navItems={[{ id: "radar", label: "My Students (Radar)", icon: Users }]}
        activeTab="radar"
        onTabChange={() => {}}
      >
        <MentorDashboardPage />
      </BrandLayout>
    );
  }

  if (user.role === "faculty") {
    const navItems = [
      { id: "heatmap", label: "Confusion Heatmap", icon: BarChart3 },
      { id: "upload", label: "Upload Notes", icon: UploadCloud },
    ];
    return (
      <BrandLayout
        navItems={navItems}
        activeTab={facultyTab}
        onTabChange={setFacultyTab}
      >
        {facultyTab === "heatmap" ? <FacultyHeatmapPage /> : <FacultyUploadPage />}
      </BrandLayout>
    );
  }

  return null;
}

export default function App() {
  return (
    <AuthProvider>
      <MainRouter />
    </AuthProvider>
  );
}
