import React from "react";
import { Box, SpaceBetween } from "@cloudscape-design/components";
import SupportPromptGroup from "@cloudscape-design/chat-components/support-prompt-group";
import type { IconProps } from "@cloudscape-design/components/icon";
import { AIAssistantIcon } from "../AIAssistantIcon";
import "./styles.css";

export interface ResearchAction {
    id: string;
    label: string;
    icon: IconProps.Name;
    prompt: string;
}

interface AIAssistantPresentationProps {
    onActionSelect: (action: ResearchAction) => void;
}

const RESEARCH_ACTIONS: ResearchAction[] = [
    {
        id: "drug-profile",
        label: "Drug Profile Analysis",
        icon: "file-open",
        prompt: "Could you analyze the drug profile and provide key insights?",
    },
    {
        id: "patient-risk",
        label: "Patient Risk Assessment",
        icon: "user-profile",
        prompt: "Please assess the patient risk factors based on the provided data.",
    },
    {
        id: "pathway-mapping",
        label: "Molecular Pathway Mapping",
        icon: "share",
        prompt: "Can you map the molecular pathways involved in this condition?",
    },
    {
        id: "drug-design",
        label: "Drug Design Hypothesis",
        icon: "search",
        prompt: "Help me develop a drug design hypothesis for this target.",
    },
];

export const AIAssistantPresentation: React.FC<AIAssistantPresentationProps> = ({
    onActionSelect,
}) => {
    return (
        <Box textAlign="center" padding={{ vertical: "xxl" }}>
            <SpaceBetween size="l">
                {/* AI Icon */}
                <AIAssistantIcon isLoading={false} size="medium" />

                {/* Title and Description */}
                <div>
                    <h2 className="assistant-title">AI Assistant for Healthcare Research</h2>
                    <p className="assistant-description">
                        Accelerate your scientific work with AI-powered guidance. Explore methods,
                        analyze data, and generate insights with specialized support designed for
                        healthcare research.
                    </p>
                </div>

                {/* CloudScape Support Prompt Group */}
                <div style={{ maxWidth: "900px", margin: "0 auto" }}>
                    <SupportPromptGroup
                        onItemClick={({ detail }) => {
                            const action = RESEARCH_ACTIONS.find((a) => a.id === detail.id);
                            if (action) {
                                onActionSelect(action);
                            }
                        }}
                        alignment="horizontal"
                        ariaLabel="Research prompt suggestions"
                        items={RESEARCH_ACTIONS.map((action) => ({
                            text: action.label,
                            id: action.id,
                        }))}
                    />
                </div>
            </SpaceBetween>
        </Box>
    );
};
