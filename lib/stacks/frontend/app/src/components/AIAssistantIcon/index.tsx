import React from "react";
import "./styles.css";

interface AIAssistantIconProps {
    isLoading?: boolean;
    size?: "small" | "medium" | "large";
}

export const AIAssistantIcon: React.FC<AIAssistantIconProps> = ({
    isLoading = false,
    size = "large",
}) => {
    const sizeMap = {
        small: { outer: 120, middle: 90, inner: 60 },
        medium: { outer: 200, middle: 150, inner: 100 },
        large: { outer: 280, middle: 210, inner: 140 },
    };

    const dimensions = sizeMap[size];

    return (
        <div className="ai-assistant-icon-container">
            <div
                className={`ai-circle ai-circle-outer ${isLoading ? "loading" : "idle"}`}
                style={{
                    width: `${dimensions.outer}px`,
                    height: `${dimensions.outer}px`,
                }}
            >
                <div
                    className={`ai-circle ai-circle-middle ${isLoading ? "loading" : "idle"}`}
                    style={{
                        width: `${dimensions.middle}px`,
                        height: `${dimensions.middle}px`,
                    }}
                >
                    <div
                        className={`ai-circle ai-circle-inner ${isLoading ? "loading" : "idle"}`}
                        style={{
                            width: `${dimensions.inner}px`,
                            height: `${dimensions.inner}px`,
                        }}
                    >
                        <div
                            style={{
                                fontSize:
                                    size === "small" ? "24px" : size === "medium" ? "36px" : "48px",
                                lineHeight: 1,
                            }}
                        >
                            🧬
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};
