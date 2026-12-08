// React
import React from "react"
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom"

// Third Party
import { QueryClientProvider } from "@tanstack/react-query";
import { AaReactProvider, AuthBase, createQueryClient, ErrorPage } from "aa-geuthur-react";
import { NuqsAdapter } from "nuqs/adapters/react-router/v8";

// AA Onboarding
import { AppName, ProjectName } from "@/constants";
import ChecklistPage from "@/Pages/ChecklistPage";
import MemberChecklistPage from "@/Pages/MemberChecklistPage";
import MembersPage from "@/Pages/MembersPage";
import StyleGuide from "@/Pages/StyleGuide";

const queryClient = createQueryClient();

function Routing() {
  return (
    <React.StrictMode>
      <AaReactProvider projectName={ProjectName} appName={AppName}>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <NuqsAdapter>
            <Routes>
              <Route path={`/${ProjectName}/`} element={<AuthBase fluidOnSmallScreens />}>
                <Route index element={<ChecklistPage />} />
                <Route path="members/" element={<MembersPage />} />
                <Route path="members/:userId/" element={<MemberChecklistPage />} />
                <Route path="styleguide/" element={<StyleGuide />} />
                <Route path="*" element={<ErrorPage />} />
              </Route>
              <Route path="*" element={<Navigate to={`/${ProjectName}/`} replace />} />
            </Routes>
          </NuqsAdapter>
        </BrowserRouter>
      </QueryClientProvider>
      </AaReactProvider>
    </React.StrictMode>
  )
}

export default Routing
