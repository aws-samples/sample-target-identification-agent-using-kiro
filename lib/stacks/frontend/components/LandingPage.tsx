import React from "react";
import type { FC } from "react";
import {
    AppLayout,
    BreadcrumbGroup,
    Button,
    Container,
    ContentLayout,
    Header,
    Link,
    Pagination,
    Table,
    Box,
    SpaceBetween,
    ColumnLayout,
    TableProps,
} from "@cloudscape-design/components";
import { useCollection } from "@cloudscape-design/collection-hooks";
import "@cloudscape-design/global-styles/index.css";

interface ResearchItem {
    title: string;
    sequence: "In progress" | "Done";
    createDate: string;
    lastUpdateDate: string;
}

const ITEMS: ResearchItem[] = [
    {
        title: "Mechanism of action for Herceptin",
        sequence: "In progress",
        createDate: "Sep 2, 2025",
        lastUpdateDate: "Sep 3, 2025",
    },
    {
        title: "FDA Adverse Event Reporting System study",
        sequence: "Done",
        createDate: "Sep 2, 2025",
        lastUpdateDate: "Sep 3, 2025",
    },
    {
        title: "BioGRID study",
        sequence: "In progress",
        createDate: "Sep 2, 2025",
        lastUpdateDate: "Sep 3, 2025",
    },
    {
        title: "Human Protein Atlas study",
        sequence: "Done",
        createDate: "Sep 2, 2025",
        lastUpdateDate: "Sep 3, 2025",
    },
    {
        title: "ZINC Database study",
        sequence: "Done",
        createDate: "Sep 2, 2025",
        lastUpdateDate: "Sep 3, 2025",
    },
];

export const LandingPage: FC = () => {
    const {
        items: collectionItems,
        actions,
        filteredItemsCount,
        collectionProps,
    } = useCollection(ITEMS, {
        filtering: {
            empty: "No resources found",
            noMatch: "No matches found",
        },
        pagination: { pageSize: 5 },
        sorting: {},
        selection: {},
    });

    const BREADCRUMBS = [
        { text: "Target ID", href: "#" },
        { text: "Your AI powered research workspace", href: "#" },
    ];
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
                            {...collectionProps}
                            header={
                                <Header
                                    counter={`(${items.length})`}
                                    actions={
                                        <Button variant="primary">Create a new research</Button>
                                    }
                                >
                                    Research list
                                </Header>
                            }
                            columnDefinitions={[
                                {
                                    id: "title",
                                    header: "Research title",
                                    cell: (item) => <Link href="#">{item.title}</Link>,
                                    sortingField: "title",
                                },
                                {
                                    id: "sequence",
                                    header: "Sequence",
                                    cell: (item) => item.sequence,
                                    sortingField: "sequence",
                                },
                                {
                                    id: "createDate",
                                    header: "Create date",
                                    cell: (item) => item.createDate,
                                    sortingField: "createDate",
                                },
                                {
                                    id: "lastUpdateDate",
                                    header: "Last update date",
                                    cell: (item) => item.lastUpdateDate,
                                    sortingField: "lastUpdateDate",
                                },
                            ]}
                            items={collectionItems}
                            pagination={<Pagination {...actions.pagination} />}
                            filter={
                                <SearchField
                                    {...actions.filtering}
                                    placeholder="Find resources"
                                    filteringAriaLabel="Filter resources"
                                />
                            }
                        />
                    </SpaceBetween>
                </ContentLayout>
            }
            headerSelector="#header"
            navigationHide={true}
            toolsHide={false}
        />
    );
};
