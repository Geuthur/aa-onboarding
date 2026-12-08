// React
import { useMemo } from "react";
import { Link } from "react-router-dom";

// Third Party
import { useQuery } from "@tanstack/react-query";
import { BaseSectionHeader, BaseTable, createBaseColumnHelper, formatDate } from "aa-geuthur-react";
import { parseAsBoolean, useQueryState } from "nuqs";
import { Card, Form } from "react-bootstrap";
import { useTranslation } from "react-i18next";

// AA Onboarding
import { checklistQueryKeys, loadMembers } from "@/Api/calls/checklist";
import type { MemberSchema } from "@/Api/schema";
import { ProjectName } from "@/constants";

const columnHelper = createBaseColumnHelper<MemberSchema>();

/** The members with their open steps for the mentors. */
export const MembersPage = () => {
  const { t } = useTranslation();
  const [newbiesOnly, setNewbiesOnly] = useQueryState("newbies", parseAsBoolean.withDefault(true));

  const { data, isLoading, isFetching, isError } = useQuery({
    queryKey: checklistQueryKeys.members(newbiesOnly),
    queryFn: () => loadMembers(newbiesOnly),
  });

  const columns = useMemo(
    () => [
      columnHelper.accessor("character_name", {
        header: t("Character"),
        cell: ({ row }) => (
          <div className="d-flex align-items-center gap-2">
            {row.original.portrait_url && (
              <img src={row.original.portrait_url} alt="" className="rounded" width={32} height={32} />
            )}
            <span>{row.original.character_name}</span>
          </div>
        ),
      }),
      columnHelper.accessor("corporation_name", {
        header: t("Corporation"),
        cell: ({ getValue }) => getValue() ?? "-",
      }),
      columnHelper.accessor("joined_corporation_at", {
        header: t("Joined"),
        enableColumnFilter: false,
        cell: ({ getValue }) => formatDate(getValue()),
      }),
      columnHelper.display({
        id: "is_newbie",
        header: t("New"),
        cell: ({ row }) => (row.original.is_newbie ? <span className="badge bg-info">{t("New")}</span> : null),
      }),
      columnHelper.accessor("open_count", {
        header: t("Open"),
        meta: { align: "right" },
        enableColumnFilter: false,
        cell: ({ getValue }) => <span className={`badge ${getValue() > 0 ? "bg-danger" : "bg-success"}`}>{getValue()}</span>,
      }),
      columnHelper.accessor("unconfirmed_count", {
        header: t("Unconfirmed"),
        meta: { align: "right" },
        enableColumnFilter: false,
        cell: ({ getValue }) => (
          <span className={`badge ${getValue() > 0 ? "bg-warning text-dark" : "bg-secondary"}`}>{getValue()}</span>
        ),
      }),
      columnHelper.display({
        id: "actions",
        header: "",
        meta: { align: "right" },
        cell: ({ row }) => (
          <Link
            className="btn btn-sm btn-primary"
            to={`/${ProjectName}/members/${row.original.user_id}/`}
            aria-label={t("Open the checklist of {{name}}", { name: row.original.character_name })}
          >
            {t("Checklist")}
          </Link>
        ),
      }),
    ],
    [t],
  );

  return (
    <Card className="border-0 bg-transparent">
      <BaseSectionHeader name={t("Members")}>
        <Form.Check
          type="switch"
          id="only-new-members"
          label={t("Only new members")}
          checked={newbiesOnly}
          onChange={(event) => void setNewbiesOnly(event.currentTarget.checked)}
        />
      </BaseSectionHeader>
      <BaseTable
        columns={columns}
        data={data ?? []}
        isLoading={isLoading}
        isFetching={isFetching}
        isError={isError}
        loadingText={t("Loading members...")}
        emptyText={t("No members found.")}
        exportFileName="members.csv"
        getRowId={(row) => String(row.user_id)}
      />
    </Card>
  );
};

export default MembersPage;
