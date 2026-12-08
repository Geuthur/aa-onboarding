// Third Party
import { useQuery } from "@tanstack/react-query";
import { BaseSectionHeader, ErrorLoader, FetchingLoader } from "aa-geuthur-react";
import { Card } from "react-bootstrap";
import { useTranslation } from "react-i18next";

// AA Onboarding
import { checklistQueryKeys, loadChecklist } from "@/Api/calls/checklist";
import { Checklist } from "@/Components/Checklist/Checklist";

/** The own onboarding checklist. */
export const ChecklistPage = () => {
  const { t } = useTranslation();
  const { data, isLoading, error } = useQuery({
    queryKey: checklistQueryKeys.own,
    queryFn: loadChecklist,
  });

  return (
    <Card className="border-0 bg-transparent">
      <BaseSectionHeader name={t("Checklist")} />
      {isLoading && <FetchingLoader message={t("Loading checklist...")} />}
      {error && <ErrorLoader message={error.message} />}
      {data && <Checklist checklist={data} mode="own" />}
    </Card>
  );
};

export default ChecklistPage;
