import type { FC } from "react";
import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import {
    BreadcrumbGroup,
    Button,
    ContentLayout,
    Header,
    Link,
    Icon,
    Pagination,
    TextFilter,
    Table,
    Box,
    SpaceBetween,
    ColumnLayout,
    Alert,
    Modal,
    FormField,
    Input,
    StatusIndicator,
} from "@cloudscape-design/components";
import { useCollection } from "@cloudscape-design/collection-hooks";
import "@cloudscape-design/global-styles/index.css";
import Layout from "../../common/components/Layout";
import {
    listResearchSessions,
    generateSessionTitle,
    deleteResearchSession,
} from "../../services/memory-api";
import { formatSessionDate, compareTimestamps } from "../../utils/dateFormatting";

interface ResearchItem {
    sessionId: string;
    title: string;
    sequence: "In progress" | "Completed";
    createDate: string;
    createDateRaw: string | null;
    createDateFull: string;
    lastUpdateDate: string;
    lastUpdateDateRaw: string | null;
    lastUpdateDateFull: string;
    status: "in_progress" | "completed";
    archivedPdfKey?: string;
}

const BREADCRUMBS = [
    { text: "Target ID", href: "#" },
    { text: "Your AI powered research workspace", href: "#" },
];

const Landing: FC = () => {
    const navigate = useNavigate();
    const [researchItems, setResearchItems] = useState<ResearchItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [showCreateModal, setShowCreateModal] = useState(false);
    const [researchName, setResearchName] = useState("");
    const [showDeleteModal, setShowDeleteModal] = useState(false);
    const [sessionToDelete, setSessionToDelete] = useState<ResearchItem | null>(null);
    const [isDeleting, setIsDeleting] = useState(false);
    const [showPdfModal, setShowPdfModal] = useState(false);
    const [pdfUrl, setPdfUrl] = useState<string | null>(null);
    const [pdfLoading, setPdfLoading] = useState(false);
    const [selectedPdfSession, setSelectedPdfSession] = useState<ResearchItem | null>(null);

    // Load research sessions on mount
    useEffect(() => {
        loadResearchSessions();
    }, []);

    const loadResearchSessions = async () => {
        setLoading(true);
        setError(null);

        try {
            const sessions = await listResearchSessions();

            console.log("[Landing Page] Received sessions from API:", sessions);

            // Transform sessions to ResearchItem format
            const items: ResearchItem[] = sessions.map((session) => {
                try {
                    console.log(`[Landing Page] Processing session ${session.sessionId}:`, {
                        firstEventTimestamp: session.firstEventTimestamp,
                        lastEventTimestamp: session.lastEventTimestamp,
                    });

                    // Format dates using utility function
                    const createDateFormatted = formatSessionDate(session.firstEventTimestamp);
                    const lastUpdateDateFormatted = formatSessionDate(session.lastEventTimestamp);

                    // Use research name if available, otherwise fall back to session ID
                    const title = session.researchName
                        ? session.researchName
                        : generateSessionTitle(
                              `Research Session ${session.sessionId.substring(0, 8)}`
                          );

                    // Map status to sequence display
                    const status = session.status || "in_progress";
                    const sequence = status === "completed" ? "Completed" : "In progress";

                    return {
                        sessionId: session.sessionId,
                        title: title,
                        sequence: sequence,
                        status: status,
                        archivedPdfKey: session.archivedPdfKey,
                        createDate: createDateFormatted.display,
                        createDateRaw: createDateFormatted.raw,
                        createDateFull: createDateFormatted.full,
                        lastUpdateDate: lastUpdateDateFormatted.display,
                        lastUpdateDateRaw: lastUpdateDateFormatted.raw,
                        lastUpdateDateFull: lastUpdateDateFormatted.full,
                    };
                } catch (error) {
                    console.error(
                        `[Landing Page] Error processing session ${session.sessionId}:`,
                        error
                    );
                    // Return a fallback item so we don't lose the entire list
                    // Use research name if available, otherwise fall back to session ID
                    const title = session.researchName
                        ? session.researchName
                        : generateSessionTitle(
                              `Research Session ${session.sessionId.substring(0, 8)}`
                          );

                    const status = session.status || "in_progress";
                    const sequence = status === "completed" ? "Completed" : "In progress";

                    return {
                        sessionId: session.sessionId,
                        title: title,
                        sequence: sequence,
                        status: status,
                        archivedPdfKey: session.archivedPdfKey,
                        createDate: "Error",
                        createDateRaw: null,
                        createDateFull: "Error processing date",
                        lastUpdateDate: "Error",
                        lastUpdateDateRaw: null,
                        lastUpdateDateFull: "Error processing date",
                    };
                }
            });

            setResearchItems(items);
            console.log(
                `[Landing Page] Loaded ${items.length} research sessions with formatted dates`
            );
        } catch (err) {
            console.error("[Landing Page] Failed to load research sessions:", err);
            const errorMessage =
                err instanceof Error ? err.message : "Failed to load research sessions";
            setError(errorMessage);
            // Set empty array on error
            setResearchItems([]);
        } finally {
            setLoading(false);
        }
    };

    const {
        items: collectionItems,
        collectionProps,
        filterProps,
        paginationProps,
    } = useCollection(researchItems, {
        filtering: {
            empty: (
                <Box textAlign="center">
                    No research sessions found. Create a new research to get started.
                </Box>
            ),
            noMatch: <Box textAlign="center">No matches found</Box>,
        },
        pagination: { pageSize: 5 },
        sorting: {},
        selection: {},
    });

    // Calculate summary statistics
    const totalResearch = researchItems.length;
    const ongoingResearch = researchItems.filter((item) => item.status === "in_progress").length;
    const completedResearch = researchItems.filter((item) => item.status === "completed").length;

    // Handle create research
    const handleCreateResearch = () => {
        if (researchName.trim()) {
            // Navigate to new research page with the name as a query parameter
            navigate(`/research/new?name=${encodeURIComponent(researchName.trim())}`);
            setShowCreateModal(false);
            setResearchName("");
        }
    };

    const handleModalDismiss = () => {
        setShowCreateModal(false);
        setResearchName("");
    };

    const handleDeleteClick = (item: ResearchItem) => {
        setSessionToDelete(item);
        setShowDeleteModal(true);
    };

    const handleDeleteConfirm = async () => {
        if (!sessionToDelete) return;

        setIsDeleting(true);
        console.log(
            "[Landing Page] Deleting session:",
            sessionToDelete.sessionId,
            sessionToDelete.title
        );

        try {
            await deleteResearchSession(sessionToDelete.sessionId);

            console.log(
                "[Landing Page] ✅ Session deleted successfully:",
                sessionToDelete.sessionId
            );

            // Remove from local state
            setResearchItems((prev) =>
                prev.filter((item) => item.sessionId !== sessionToDelete.sessionId)
            );

            console.log("[Landing Page] Session removed from UI");

            // Close modal
            setShowDeleteModal(false);
            setSessionToDelete(null);
        } catch (err) {
            console.error("[Landing Page] ❌ Failed to delete session:", err);
            const errorMessage =
                err instanceof Error ? err.message : "Failed to delete research session";
            setError(errorMessage);
        } finally {
            setIsDeleting(false);
        }
    };

    const handleDeleteCancel = () => {
        setShowDeleteModal(false);
        setSessionToDelete(null);
    };

    const handleViewPdf = async (item: ResearchItem) => {
        if (!item.archivedPdfKey) return;

        setSelectedPdfSession(item);
        setShowPdfModal(true);
        setPdfLoading(true);
        setPdfUrl(null);

        try {
            // Get presigned URL from backend API
            const { get } = await import("aws-amplify/api");

            console.log("[Landing Page] Getting presigned URL for session:", item.sessionId);

            const restOperation = get({
                apiName: "memoryApi",
                path: `/memory/sessions/${item.sessionId}/pdf-url`,
            });

            const { body } = await restOperation.response;
            const response = (await body.json()) as any;

            console.log("[Landing Page] Got presigned URL");
            setPdfUrl(response.url);
        } catch (err) {
            console.error("[Landing Page] Failed to load PDF:", err);
            const errorMessage = err instanceof Error ? err.message : "Failed to load PDF";
            setError(errorMessage);
            setShowPdfModal(false);
        } finally {
            setPdfLoading(false);
        }
    };

    const handleClosePdfModal = () => {
        setShowPdfModal(false);
        setPdfUrl(null);
        setSelectedPdfSession(null);
    };

    return (
        <Layout
            content={
                <ContentLayout
                    header={
                        <SpaceBetween size="l">
                            <BreadcrumbGroup items={BREADCRUMBS} />
                            <Header variant="h1">Your AI powered research workspace</Header>
                        </SpaceBetween>
                    }
                >
                    <SpaceBetween size="l">
                        {/* Error Alert */}
                        {error && (
                            <Alert
                                type="error"
                                dismissible
                                onDismiss={() => setError(null)}
                                action={<Button onClick={loadResearchSessions}>Retry</Button>}
                            >
                                {error}
                            </Alert>
                        )}

                        <div
                            style={{
                                borderRadius: "16px",
                                border: "1px solid #C6C6CD",
                                background: "linear-gradient(90deg, #D1F1FF 0.18%, #F2E6FF 95.33%)",
                                padding: "20px",
                            }}
                        >
                            <Header variant="h2">
                                <span style={{ color: "#1b314b" }}>Summary</span>
                            </Header>
                            <Box padding={{ top: "s" }}>
                                <ColumnLayout columns={4} variant="text-grid">
                                    <div>
                                        <Box variant="awsui-key-label">
                                            <span style={{ color: "#1b314b" }}>Total Research</span>
                                        </Box>
                                        <Box variant="awsui-value-large">
                                            <span style={{ color: "#1b314b" }}>
                                                {totalResearch}
                                            </span>
                                        </Box>
                                    </div>
                                    <div>
                                        <Box variant="awsui-key-label">
                                            <span style={{ color: "#1b314b" }}>Ongoing</span>
                                        </Box>
                                        <Box variant="awsui-value-large">
                                            <span style={{ color: "#1b314b" }}>
                                                {ongoingResearch}
                                            </span>
                                        </Box>
                                    </div>
                                    <div>
                                        <Box variant="awsui-key-label">
                                            <span style={{ color: "#1b314b" }}>Completed</span>
                                        </Box>
                                        <Box variant="awsui-value-large">
                                            <span style={{ color: "#1b314b" }}>
                                                {completedResearch}
                                            </span>
                                        </Box>
                                    </div>
                                </ColumnLayout>
                            </Box>
                        </div>

                        <Table
                            {...collectionProps}
                            loading={loading}
                            loadingText="Loading research sessions..."
                            header={
                                <Header
                                    counter={`(${researchItems.length})`}
                                    actions={
                                        <Button
                                            variant="primary"
                                            iconName="gen-ai"
                                            onClick={() => setShowCreateModal(true)}
                                        >
                                            Create a new research
                                        </Button>
                                    }
                                >
                                    Research list
                                </Header>
                            }
                            columnDefinitions={[
                                {
                                    id: "title",
                                    header: "Research title",
                                    cell: (item) => (
                                        <SpaceBetween direction="horizontal" size="xs">
                                            {item.archivedPdfKey ? (
                                                <>
                                                    <span>{item.title}</span>
                                                    <Link onFollow={() => handleViewPdf(item)}>
                                                        <span style={{ color: "#91969cff" }}>
                                                            - View PDF
                                                        </span>{" "}
                                                        <Icon name="external" variant="subtle" />
                                                    </Link>
                                                </>
                                            ) : (
                                                <Link
                                                    onFollow={() =>
                                                        navigate(`/research/${item.sessionId}`)
                                                    }
                                                >
                                                    {item.title}
                                                </Link>
                                            )}
                                        </SpaceBetween>
                                    ),
                                    sortingField: "title",
                                },
                                {
                                    id: "sequence",
                                    header: "Status",
                                    cell: (item) => (
                                        <StatusIndicator
                                            type={
                                                item.status === "completed"
                                                    ? "success"
                                                    : "in-progress"
                                            }
                                        >
                                            {item.sequence}
                                        </StatusIndicator>
                                    ),
                                    sortingField: "sequence",
                                },
                                {
                                    id: "createDate",
                                    header: "Create date",
                                    cell: (item) => (
                                        <span title={item.createDateFull}>{item.createDate}</span>
                                    ),
                                    sortingComparator: (a, b) =>
                                        compareTimestamps(a.createDateRaw, b.createDateRaw),
                                },
                                {
                                    id: "lastUpdateDate",
                                    header: "Last update date",
                                    cell: (item) => (
                                        <span title={item.lastUpdateDateFull}>
                                            {item.lastUpdateDate}
                                        </span>
                                    ),
                                    sortingComparator: (a, b) =>
                                        compareTimestamps(a.lastUpdateDateRaw, b.lastUpdateDateRaw),
                                },
                                {
                                    id: "actions",
                                    header: "Actions",
                                    cell: (item) => (
                                        <Button
                                            variant="icon"
                                            iconName="remove"
                                            onClick={() => handleDeleteClick(item)}
                                            ariaLabel={`Delete ${item.title}`}
                                        />
                                    ),
                                    width: 100,
                                },
                            ]}
                            items={collectionItems}
                            pagination={<Pagination {...paginationProps} />}
                            filter={
                                <TextFilter
                                    {...filterProps}
                                    filteringPlaceholder="Find resources"
                                />
                            }
                        />

                        {/* Create Research Modal */}
                        <Modal
                            visible={showCreateModal}
                            onDismiss={handleModalDismiss}
                            header="Create New Research"
                            footer={
                                <Box float="right">
                                    <SpaceBetween direction="horizontal" size="xs">
                                        <Button variant="normal" onClick={handleModalDismiss}>
                                            Cancel
                                        </Button>
                                        <Button
                                            variant="primary"
                                            onClick={handleCreateResearch}
                                            disabled={!researchName.trim()}
                                        >
                                            Create
                                        </Button>
                                    </SpaceBetween>
                                </Box>
                            }
                        >
                            <SpaceBetween size="m">
                                <FormField
                                    label="Research name"
                                    description="Enter a descriptive name for your research session"
                                >
                                    <Input
                                        value={researchName}
                                        onChange={({ detail }) => setResearchName(detail.value)}
                                        placeholder="e.g., Herceptin Cardiotoxicity Analysis"
                                        onKeyDown={(e) => {
                                            if (e.detail.key === "Enter" && researchName.trim()) {
                                                handleCreateResearch();
                                            }
                                        }}
                                    />
                                </FormField>
                            </SpaceBetween>
                        </Modal>

                        {/* Delete Confirmation Modal */}
                        <Modal
                            visible={showDeleteModal}
                            onDismiss={handleDeleteCancel}
                            header="Delete Research Session"
                            footer={
                                <Box float="right">
                                    <SpaceBetween direction="horizontal" size="xs">
                                        <Button
                                            variant="link"
                                            onClick={handleDeleteCancel}
                                            disabled={isDeleting}
                                        >
                                            Cancel
                                        </Button>
                                        <Button
                                            variant="primary"
                                            onClick={handleDeleteConfirm}
                                            loading={isDeleting}
                                            data-button-type="danger"
                                        >
                                            Delete
                                        </Button>
                                    </SpaceBetween>
                                </Box>
                            }
                        >
                            <SpaceBetween size="m">
                                <Box>Are you sure you want to delete this research session?</Box>
                                {sessionToDelete && (
                                    <Box variant="strong">{sessionToDelete.title}</Box>
                                )}
                                <Alert type="warning">
                                    This action cannot be undone. All conversation history will be
                                    permanently deleted.
                                </Alert>
                                <Alert type="info">
                                    <strong>Automatic deletion:</strong> Research sessions are
                                    automatically deleted 30 days after their last update. You can
                                    manually delete this session now, or it will be removed
                                    automatically if inactive for 30 days.
                                </Alert>
                            </SpaceBetween>
                        </Modal>

                        {/* PDF Viewer Modal */}
                        <Modal
                            visible={showPdfModal}
                            onDismiss={handleClosePdfModal}
                            size="max"
                            header={
                                selectedPdfSession
                                    ? `${selectedPdfSession.title} - Archived PDF`
                                    : "Archived PDF"
                            }
                            footer={
                                <Box float="right">
                                    <Button variant="link" onClick={handleClosePdfModal}>
                                        Close
                                    </Button>
                                </Box>
                            }
                        >
                            {pdfLoading ? (
                                <Box textAlign="center" padding="xxl">
                                    Loading PDF...
                                </Box>
                            ) : pdfUrl ? (
                                <div style={{ width: "100%", height: "80vh" }}>
                                    <iframe
                                        src={pdfUrl}
                                        style={{
                                            width: "100%",
                                            height: "100%",
                                            border: "none",
                                        }}
                                        title="Archived Research PDF"
                                    />
                                </div>
                            ) : (
                                <Alert type="error">Failed to load PDF. Please try again.</Alert>
                            )}
                        </Modal>
                    </SpaceBetween>
                </ContentLayout>
            }
        />
    );
};

export default Landing;
