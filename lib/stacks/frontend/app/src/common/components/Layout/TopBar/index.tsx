import { TopNavigation, ButtonDropdownProps } from "@cloudscape-design/components";
import { applyMode, Mode } from "@cloudscape-design/global-styles";
import { getCurrentUser } from "aws-amplify/auth";
import { useEffect, useState } from "react";
import { useAtom } from "jotai";
import { useAuthenticator } from "@aws-amplify/ui-react";
import { appName, authedUserAtom, themeAtom, toggleThemeAtom } from "../../../atoms/AppAtoms";
import Favicon from "./aws_logo.svg";
import "./topbar-override.css";
// import Favicon from "./app-icon.png";
import AboutModal from "./AboutModal.tsx";

const TopBar = () => {
    // Jotai atoms
    const [theme] = useAtom(themeAtom);
    const [, toggleTheme] = useAtom(toggleThemeAtom);
    const { user, authStatus, signOut } = useAuthenticator((context) => [context.user]);
    const [authedUser, setAuthedUser] = useAtom(authedUserAtom);

    const [showAboutModal, setShowAboutModal] = useState(false);

    // Apply theme whenever it changes
    useEffect(() => {
        applyMode(theme);
    }, [theme]);

    const currentAuthenticatedUser = async () => {
        try {
            if (!user) {
                const { username, userId } = await getCurrentUser();
                setAuthedUser({
                    userName: username,
                    userID: userId,
                });
            } else if (user.username.includes("AmazonFederate")) {
                setAuthedUser({
                    userName: `${user.username.split("_")[1]}@amazon.com`,
                    userID: user.userId,
                });
            } else if (user.username) {
                setAuthedUser({
                    userName: user.username,
                    userID: user.userId,
                });
            } else {
                setAuthedUser(null);
            }
        } catch (err) {
            console.log(err);
        }
        return null;
    };

    useEffect(() => {
        currentAuthenticatedUser();
    }, [authStatus, user]);

    async function handleSignOut() {
        try {
            await signOut();
        } catch (error) {
            console.log("error signing out: ", error);
        }
    }

    // const handleSettingsClick = (detail: ButtonDropdownProps.ItemClickDetails) => {
    //     if (detail.id === "switch-theme") {
    //         toggleTheme();
    //     } else if (detail.id === "about") {
    //         setShowAboutModal(true);
    //     }
    // };

    const handleMenuItemClick = (detail: ButtonDropdownProps.ItemClickDetails) => {
        if (detail.id === "signout") {
            handleSignOut();
        }
    };

    return (
        <div
            style={{
                position: "sticky",
                top: 0,
                zIndex: 1000,
                backgroundColor: theme === Mode.Dark ? "#0f1b2a" : "#ffffff",
                borderBottom:
                    theme === Mode.Dark
                        ? "2px solid var(--color-border-divider-default-cx07f2)"
                        : "none",
            }}
        >
            <TopNavigation
                identity={{
                    href: "/",
                    title: appName,
                    logo: {
                        src: Favicon,
                        alt: appName,
                    },
                }}
                utilities={[
                    // {
                    //     type: "button",
                    //     iconName: "notification",
                    //     title: "Notifications",
                    //     ariaLabel: "Notifications (unread)",
                    //     badge: false,
                    //     disableUtilityCollapse: false,
                    // },
                    // {
                    //     type: "button",
                    //     iconName: "status-info",
                    //     title: "About",
                    //     ariaLabel: "About",
                    //     onClick: () => setShowAboutModal(true),
                    //     disableUtilityCollapse: false,
                    // },
                    {
                        type: "button",
                        // iconName: theme === Mode.Light ? "view-full" : "view-vertical",
                        text: theme === Mode.Light ? "🌙" : "💡",
                        ariaLabel:
                            theme === Mode.Light ? "Switch to dark theme" : "Switch to light theme",
                        title: theme === Mode.Light ? "Dark Theme" : "Light Theme",
                        onClick: () => toggleTheme(),
                        disableUtilityCollapse: false,
                    },
                    {
                        type: "menu-dropdown",
                        text: authedUser?.userName ?? "",
                        iconName: "user-profile",
                        items: [
                            {
                                id: "support-group",
                                text: "Support",
                                items: [
                                    {
                                        id: "documentation",
                                        text: "Documentation",
                                        href: "https://aws.amazon.com/bedrock/",
                                        external: true,
                                        externalIconAriaLabel: " (opens in new tab)",
                                    },
                                    {
                                        id: "feedback",
                                        text: "Feedback",
                                        href: "https://aws.amazon.com/contact-us/?cmpid=docs_headercta_contactus",
                                        external: true,
                                        externalIconAriaLabel: " (opens in new tab)",
                                    },
                                ],
                            },
                            { id: "signout", text: "Sign out" },
                        ],
                        onItemClick: ({ detail }) => handleMenuItemClick(detail),
                    },
                ]}
                i18nStrings={{
                    searchIconAriaLabel: "Search",
                    searchDismissIconAriaLabel: "Close search",
                    overflowMenuTriggerText: "More",
                    overflowMenuTitleText: "All",
                    overflowMenuBackIconAriaLabel: "Back",
                    overflowMenuDismissIconAriaLabel: "Close menu",
                }}
            />
            <AboutModal
                visible={showAboutModal}
                onDismiss={() => setShowAboutModal(false)}
                appName={appName}
            />
        </div>
    );
};

export default TopBar;
