import type { Theme } from "@cloudscape-design/components/theming";

/**
 * CloudScape theme with AWS Console-style orange buttons
 * Applies orange accent color to primary buttons matching AWS Console design
 */
export const awsConsoleTheme: Theme = {
    tokens: {
        // Primary buttons - AWS Console orange
        colorBackgroundButtonPrimaryDefault: "#ec7211",
        colorBackgroundButtonPrimaryHover: "#eb5f07",
        colorBackgroundButtonPrimaryActive: "#dd6b10",
        colorTextButtonPrimaryDefault: "#ffffff",
        colorTextButtonPrimaryHover: "#ffffff",
        colorTextButtonPrimaryActive: "#ffffff",
        // colorBorderButtonPrimaryDefault: "#ec7211",

        // Keep input focus borders blue (not orange)
        colorBorderInputFocused: "#0972d3",
        colorBorderItemFocused: "#0972d3",
    },
};

/**
 * GenAI theme with purple-to-blue gradient buttons
 * Note: CloudScape doesn't support CSS gradients in theme tokens,
 * so we use the purple color. For gradient effect, use custom CSS.
 */
export const genAiTheme: Theme = {
    tokens: {
        // Primary buttons - GenAI purple (gradient requires custom CSS)
        colorBackgroundButtonPrimaryDefault: "#8b5cf6",
        colorBackgroundButtonPrimaryHover: "#7c3aed",
        colorBackgroundButtonPrimaryActive: "#6d28d9",
        colorTextButtonPrimaryDefault: "#ffffff",
        colorTextButtonPrimaryHover: "#ffffff",
        colorTextButtonPrimaryActive: "#ffffff",
        // colorBorderButtonPrimaryDefault: "#8b5cf6",

        // Keep input focus borders blue
        colorBorderInputFocused: "#0972d3",
        colorBorderItemFocused: "#0972d3",
    },
};
