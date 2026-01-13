import { useAuthenticator } from "@aws-amplify/ui-react";
import "@aws-amplify/ui-react/styles.css";
import { Spinner } from "@cloudscape-design/components";
import { I18nProvider } from "@cloudscape-design/components/i18n";
import messages from "@cloudscape-design/components/i18n/messages/all.en";
// import { applyTheme } from "@cloudscape-design/components/theming";
import "@cloudscape-design/global-styles/index.css";
import { Amplify } from "aws-amplify";
import { fetchAuthSession } from "aws-amplify/auth";
import { createBrowserRouter, RouterProvider } from "react-router-dom";
import { FlashbarProvider } from "./common/contexts/Flashbar";
import "./common/theme/genai-gradient.css";
import Chat from "./pages/Chat";
import Error from "./pages/Error";
import Landing from "./pages/Landing";
import Login from "./pages/Login";
import NotFound from "./pages/NotFound";
import NewResearchPage from "./pages/NewResearchPage";

const LOCALE = "en";

const apiConfig = {
    headers: async () => {
        return {
            Authorization: (await fetchAuthSession()).tokens?.idToken?.toString() ?? "",
        };
    },
};
// Log environment variables for debugging
console.log("[App] Environment variables:", {
    VITE_MEMORY_API_URL: import.meta.env.VITE_MEMORY_API_URL,
    VITE_REST_API_URL: import.meta.env.VITE_REST_API_URL,
    VITE_STREAM_FUNCTION_URL: import.meta.env.VITE_STREAM_FUNCTION_URL,
});

const amplifyConfig = {
    Auth: {
        Cognito: {
            userPoolId: import.meta.env.VITE_USER_POOL_ID,
            userPoolClientId: import.meta.env.VITE_USER_POOL_CLIENT_ID,
            identityPoolId: import.meta.env.VITE_IDENTITY_POOL_ID, // REQUIRED only for Federated Authentication.
            allowGuestAccess: false,
            // OPTIONAL - Set to true to use your identity pool's unauthenticated role for unauthenticated users.
            loginWith: {
                // OPTIONAL - Hosted UI configuration
                oauth: {
                    domain: import.meta.env.VITE_USER_POOL_DOMAIN_URL,
                    scopes: ["openid"],
                    redirectSignIn: ["http://localhost:3000", import.meta.env.VITE_CALLBACK_URL],
                    redirectSignOut: ["http://localhost:3000", import.meta.env.VITE_CALLBACK_URL],
                    responseType: "code" as const, //REFRESH token will only be generated when the responseType is code.
                },
            },
        },
    },
    API: {
        GraphQL: {
            endpoint: import.meta.env.VITE_GRAPH_API_URL,
            defaultAuthMode: "userPool" as const,
        },
        REST: {
            restApi: {
                endpoint: String(import.meta.env.VITE_REST_API_URL).slice(0, -1),
            },
            ...(import.meta.env.VITE_MEMORY_API_URL && {
                memoryApi: {
                    endpoint: String(import.meta.env.VITE_MEMORY_API_URL).slice(0, -1),
                },
            }),
        },
    },
    Storage: {
        S3: {
            region: import.meta.env.VITE_REGION,
            buckets: {
                storageBucket: {
                    region: import.meta.env.VITE_REGION,
                    bucketName: import.meta.env.VITE_STORAGE_BUCKET_NAME,
                },
            },
        },
    },
};

console.log("[App] Amplify REST API config:", amplifyConfig.API.REST);

Amplify.configure(amplifyConfig, {
    API: {
        GraphQL: apiConfig,
        REST: apiConfig,
    },
});

export default function App() {
    const { authStatus } = useAuthenticator((context) => [context.authStatus]);

    const router = createBrowserRouter([
        {
            path: "*",
            element: <NotFound />,
        },
        {
            path: "/",
            element: <Landing />,
            errorElement: <Error />,
        },
        {
            path: "/research/new",
            element: <NewResearchPage />,
            errorElement: <Error />,
        },
        {
            path: "/research/:sessionId",
            element: <NewResearchPage />,
            errorElement: <Error />,
        },
        {
            path: "/chat",
            element: <Chat />,
            errorElement: <Error />,
        },
    ]);

    return (
        <div>
            {authStatus === "configuring" && <Spinner />}
            {authStatus === "unauthenticated" && <Login />}
            {authStatus === "authenticated" && (
                <>
                    <I18nProvider locale={LOCALE} messages={[messages]}>
                        <FlashbarProvider>
                            <RouterProvider router={router} />
                        </FlashbarProvider>
                    </I18nProvider>
                </>
            )}
        </div>
    );
}
