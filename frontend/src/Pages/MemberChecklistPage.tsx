// React
import { Link, useParams } from "react-router-dom";

// Third Party
import { useQuery } from "@tanstack/react-query";
import { BaseSectionHeader, ErrorLoader, FetchingLoader } from "aa-geuthur-react";
import { Card } from "react-bootstrap";
import { useTranslation } from "react-i18next";

// AA Onboarding
import { checklistQueryKeys, loadMemberChecklist } from "@/Api/calls/checklist";
import { Checklist } from "@/Components/Checklist/Checklist";
import { ProjectName } from "@/constants";

/** The checklist of one member for the mentors. */
export const MemberChecklistPage = () => {
  const { t } = useTranslation();
  const userId = Number(useParams().userId);
  const { data, isLoading, error } = useQuery({
    queryKey: checklistQueryKeys.member(userId),
    queryFn: () => loadMemberChecklist(userId),
    enabled: Number.isFinite(userId),
  });

  return (
    <Card className="border-0 bg-transparent">
      <BaseSectionHeader name={t("Member checklist")}>
        <Link className="btn btn-sm btn-outline-light" to={`/${ProjectName}/members/`}>
          {t("Back to members")}
        </Link>
      </BaseSectionHeader>
      {isLoading && <FetchingLoader message={t("Loading checklist...")} />}
      {error && <ErrorLoader message={error.message} />}
      {data && <Checklist checklist={data} mode="mentor" />}
    </Card>
  );
};

export default MemberChecklistPage;
