import React from "react";
import type { FC } from "react";
import { useNavigate } from "react-router-dom";
import {
    AppLayout,
    BreadcrumbGroup,
    Button,
    Container,
    ContentLayout,
    Header,
    // Link,
    Pagination,
    Table,
    Box,
    SpaceBetween,
    ColumnLayout,
    // TableProps,
    // NonCancelableCustomEvent,
    // PaginationProps,
    Modal,
    FormField,
    Input,
} from "@cloudscape-design/components";
import { useCollection } from "@cloudscape-design/collection-hooks";
import { COLUMN_DEFINITIONS } from "./columnDefinitions";
import { ITEMS } from "./data";
import { BREADCRUMBS } from "./constants";
import { SummaryGrid } from "./SummaryGrid";
import type { ResearchItem } from "../../types/research";
import "./styles.css";

export const LandingPage: FC = () => {
    const navigate = useNavigate();
    const [currentPage, setCurrentPage] = React.useState(1);
    const [filteringText, setFilteringText] = React.useState("");
    const [showCreateModal, setShowCreateModal] = React.useState(false);
    const [researchName, setResearchName] = React.useState("");

    const { items, actions, filteredItemsCount } = useCollection(ITEMS, {
        filtering: {
            empty: "No resources found",
            noMatch: "No matches found",
        },
        pagination: { pageSize: 5 },
        sorting: { defaultState: { sortingColumn: COLUMN_DEFINITIONS[0] } },
        selection: {},
    });

    const handleCreateResearch = () => {
        if (researchName.trim()) {
            navigate(`/research/new?name=${encodeURIComponent(researchName.trim())}`);
            setShowCreateModal(false);
            setResearchName("");
        }
    };

    const handleModalDismiss = () => {
        setShowCreateModal(false);
        setResearchName("");
    };

    return (
        <AppLayout
            content={
                <ContentLayout
                    header={
                        <SpaceBetween size="l">
                            <BreadcrumbGroup items={BREADCRUMBS} />
                            <Header variant="h1" description="Description">
                                Your AI powered research workspace
                            </Header>
                        </SpaceBetween>
                    }
                >
                    <SpaceBetween size="l">
                        <Container header={<Header variant="h2">Summary</Header>}>
                            <ColumnLayout columns={4} variant="text-grid">
                                <div>
                                    <Box variant="awsui-key-label">Total Research</Box>
                                    <Box variant="awsui-value-large">5</Box>
                                </div>
                                <div>
                                    <Box variant="awsui-key-label">Ongoing</Box>
                                    <Box variant="awsui-value-large">2</Box>
                                </div>
                                <div>
                                    <Box variant="awsui-key-label">Insights</Box>
                                    <Box variant="awsui-value-large">7</Box>
                                </div>
                                <div>
                                    <Box variant="awsui-key-label">Sent to web lab</Box>
                                    <Box variant="awsui-value-large">4</Box>
                                </div>
                            </ColumnLayout>
                        </Container>

                        <Table
                            header={
                                <Header
                                    counter={`(${ITEMS.length})`}
                                    actions={
                                        <Button
                                            variant="primary"
                                            onClick={() => setShowCreateModal(true)}
                                        >
                                            Create a new research
                                        </Button>
                                    }
                                >
                                    Research list
                                </Header>
                            }
                            columnDefinitions={COLUMN_DEFINITIONS}
                            items={items}
                            pagination={
                                <Pagination
                                    currentPageIndex={currentPage}
                                    pagesCount={Math.ceil(items.length / 5)}
                                    onChange={({ detail }) =>
                                        setCurrentPage(detail.currentPageIndex)
                                    }
                                />
                            }
                            filter={<div></div>}
                        />

                        {/* Create Research Modal */}
                        <Modal
                            visible={showCreateModal}
                            onDismiss={handleModalDismiss}
                            header="Create New Research"
                            footer={
                                <Box float="right">
                                    <SpaceBetween direction="horizontal" size="xs">
                                        <Button variant="link" onClick={handleModalDismiss}>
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
                    </SpaceBetween>
                </ContentLayout>
            }
            headerSelector="#header"
            navigationHide={true}
            toolsHide={false}
        />
    );
};
