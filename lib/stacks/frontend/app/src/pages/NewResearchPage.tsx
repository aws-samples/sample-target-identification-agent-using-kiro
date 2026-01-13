import { useState, useEffect, useRef } from "react";
import { useParams, useNavigate, useSearchParams } from "react-router-dom";
import {
    AppLayout,
    Header,
    BreadcrumbGroup,
    SpaceBetween,
    Button,
    Box,
    Alert,
    Textarea,
    StatusIndicator,
    ButtonGroup,
} from "@cloudscape-design/components";
import ChatBubble from "@cloudscape-design/chat-components/chat-bubble";
import Avatar from "@cloudscape-design/chat-components/avatar";
import LoadingBar from "@cloudscape-design/chat-components/loading-bar";
import ReactMarkdown from "react-markdown";
import { useAtom } from "jotai";
import { Navigation } from "../components/Navigation";
import { AIAssistantPresentation, ResearchAction } from "../components/AIAssistantPresentation";
import { AIAssistantIcon } from "../components/AIAssistantIcon";
import { streamAgentEvents, AgentEvent } from "../services/agentcore-stream";
import {
    getConversationHistory,
    archiveSession,
    listResearchSessions,
} from "../services/memory-api";
import TopBar from "../common/components/Layout/TopBar";
import { authedUserAtom } from "../common/atoms/AppAtoms";

const BREADCRUMBS = [
    { text: "TargetID", href: "/" },
    { text: "new conversation", href: "" },
];

interface Message {
    id: string;
    type: "user" | "assistant";
    content: string;
    timestamp: Date;
    isStreaming?: boolean;
    isError?: boolean;
}

interface QuestionNavItem {
    id: string;
    question: string;
    truncated: string;
}

export default function NewResearchPage() {
    const { sessionId: urlSessionId } = useParams<{ sessionId?: string }>();
    const navigate = useNavigate();
    const [searchParams] = useSearchParams();
    const [sessionId, setSessionId] = useState<string>("");
    const [researchName, setResearchName] = useState<string>("");
    const [message, setMessage] = useState("");
    const [messages, setMessages] = useState<Message[]>([]);
    const [isLoading, setIsLoading] = useState(false);
    const [isLoadingHistory, setIsLoadingHistory] = useState(false);
    const [historyError, setHistoryError] = useState<string | null>(null);
    const [navigationOpen, setNavigationOpen] = useState(false);
    const [authedUser] = useAtom(authedUserAtom);
    const cleanupRef = useRef<(() => void) | null>(null);
    const [sessionStatus, setSessionStatus] = useState<"in_progress" | "completed">("in_progress");
    const [isUpdatingStatus] = useState(false);
    const [isSummarizing, setIsSummarizing] = useState(false);
    const messageRefs = useRef<{ [key: string]: HTMLDivElement | null }>({});
    const messagesEndRef = useRef<HTMLDivElement | null>(null);
    // const [toolsOpen, setToolsOpen] = useState(true);

    // Initialize or load session
    useEffect(() => {
        // Get research name from query parameter (only on initial load)
        const nameParam = searchParams.get("name");
        console.log("[NewResearchPage] Query param name:", nameParam);
        if (nameParam && !researchName) {
            // Only set if we don't already have a research name
            setResearchName(nameParam);
            console.log("[NewResearchPage] Set research name to:", nameParam);
        }

        if (urlSessionId) {
            // Resuming existing session
            setSessionId(urlSessionId);
            loadConversationHistory(urlSessionId);
        } else {
            // New session - generate UUID
            const newSessionId = crypto.randomUUID();
            setSessionId(newSessionId);
            // Update URL to include session ID (remove query params)
            navigate(`/research/${newSessionId}`, { replace: true });
        }
    }, [urlSessionId, navigate, searchParams]);

    const loadConversationHistory = async (sessionId: string) => {
        setIsLoadingHistory(true);
        setHistoryError(null);

        try {
            // Load conversation history
            const history = await getConversationHistory(sessionId);

            // Transform history to Message format
            const loadedMessages: Message[] = history.map((msg, index) => ({
                id: `loaded-${index}`,
                type: msg.role === "user" ? "user" : "assistant",
                content: msg.content,
                timestamp: new Date(msg.timestamp),
            }));

            // Sort messages by timestamp in ascending order (oldest first)
            loadedMessages.sort((a, b) => a.timestamp.getTime() - b.timestamp.getTime());

            setMessages(loadedMessages);
            console.log(`Loaded ${loadedMessages.length} messages for session ${sessionId}`);

            // Load session status
            try {
                const sessions = await listResearchSessions();
                const currentSession = sessions.find((s) => s.sessionId === sessionId);
                if (currentSession && currentSession.status) {
                    setSessionStatus(currentSession.status);
                    console.log(`Loaded session status: ${currentSession.status}`);
                }
            } catch (statusError) {
                console.warn("Failed to load session status:", statusError);
                // Non-critical, continue with default status
            }
        } catch (error) {
            console.error("Failed to load conversation history:", error);
            const errorMessage =
                error instanceof Error ? error.message : "Failed to load conversation history";
            setHistoryError(errorMessage);
        } finally {
            setIsLoadingHistory(false);
        }
    };

    const handleRetryLoadHistory = () => {
        if (sessionId) {
            loadConversationHistory(sessionId);
        }
    };

    // Extract user questions for navigation
    const questionNavItems: QuestionNavItem[] = messages
        .filter(
            (msg) =>
                msg.type === "user" && !msg.content.startsWith("Provide a comprehensive summary")
        )
        .map((msg) => ({
            id: msg.id,
            question: msg.content,
            truncated: msg.content.length > 60 ? msg.content.substring(0, 57) + "..." : msg.content,
        }));

    // Scroll to a specific message
    const scrollToMessage = (messageId: string) => {
        const element = messageRefs.current[messageId];
        if (element) {
            element.scrollIntoView({ behavior: "smooth", block: "start" });
            // Highlight briefly
            element.style.backgroundColor = "#f0f8ff";
            setTimeout(() => {
                element.style.backgroundColor = "";
            }, 2000);
        }
    };

    const handleToggleComplete = async () => {
        if (!sessionId) return;

        // Simply navigate back to landing page without archiving
        navigate("/");
    };

    const handleSummarizeAndComplete = async () => {
        if (!sessionId || !authedUser?.userID) return;

        // Only allow for in-progress sessions
        if (sessionStatus === "completed") {
            setHistoryError("This session has already been archived.");
            return;
        }

        setIsSummarizing(true);

        try {
            // Generate a summary request with specific formatting instructions
            const summaryPrompt = `Summarize this drug discovery research conversation in under 2000 words. Use this exact structure:

**Key Findings**:
- [3-5 most critical discoveries only]

**Recommendations**:
- [2-3 actionable next steps]

Rules: No introductions, no "here's a summary", no thank you messages, no conclusions. Just the structured content above. Be concise and specific.`;

            // Generate unique request ID
            const requestId = crypto.randomUUID();

            // Create assistant message placeholder for summary (no user message shown)
            const assistantMessageId = `msg-${Date.now()}`;
            const assistantMessage: Message = {
                id: assistantMessageId,
                type: "assistant",
                content: "",
                timestamp: new Date(),
                isStreaming: true,
            };

            // Add assistant message placeholder with header
            setMessages((prev) => [...prev, assistantMessage]);

            let summaryContent = "";

            // Start streaming from AgentCore for summary
            const cleanup = await streamAgentEvents(
                requestId,
                summaryPrompt,
                sessionId,
                authedUser.userID,
                (event: AgentEvent) => {
                    if (event.event_type === "response" && event.content) {
                        summaryContent += event.content;
                        setMessages((prev) =>
                            prev.map((msg) =>
                                msg.id === assistantMessageId
                                    ? {
                                          ...msg,
                                          content: "## Research Summary\n\n" + summaryContent,
                                      }
                                    : msg
                            )
                        );
                    } else if (event.event_type === "complete") {
                        setMessages((prev) =>
                            prev.map((msg) =>
                                msg.id === assistantMessageId ? { ...msg, isStreaming: false } : msg
                            )
                        );

                        // After summary is complete, wait a bit for user to read, then archive
                        console.log(
                            "[NewResearchPage] Summary complete, waiting before archiving..."
                        );
                        setTimeout(() => {
                            archiveSession(sessionId)
                                .then(() => {
                                    setSessionStatus("completed");
                                    console.log(
                                        `[NewResearchPage] Archived session with summary ${sessionId}`
                                    );
                                    // Give user more time to read the summary before redirecting
                                    setTimeout(() => navigate("/"), 6000);
                                })
                                .catch((error) => {
                                    console.error(
                                        "[NewResearchPage] Failed to archive after summary:",
                                        error
                                    );
                                    setHistoryError(
                                        error instanceof Error
                                            ? error.message
                                            : "Failed to archive session"
                                    );
                                })
                                .finally(() => setIsSummarizing(false));
                        }, 6000); // Wait 2 seconds after summary completes before archiving
                    } else if (event.event_type === "error") {
                        setMessages((prev) =>
                            prev.map((msg) =>
                                msg.id === assistantMessageId
                                    ? {
                                          ...msg,
                                          content: `Error: ${event.error_message || "Failed to generate summary"}`,
                                          isStreaming: false,
                                          isError: true,
                                      }
                                    : msg
                            )
                        );
                        setIsSummarizing(false);
                    }
                },
                (error) => {
                    console.error("Summary stream error:", error);
                    const errorMessage =
                        error instanceof Error ? error.message : "Failed to generate summary";
                    setMessages((prev) =>
                        prev.map((msg) =>
                            msg.id === assistantMessageId
                                ? {
                                      ...msg,
                                      content: `Error: ${errorMessage}`,
                                      isStreaming: false,
                                      isError: true,
                                  }
                                : msg
                        )
                    );
                    setIsSummarizing(false);
                }
            );

            cleanupRef.current = cleanup;
        } catch (error) {
            console.error("[NewResearchPage] Failed to generate summary:", error);
            setHistoryError(error instanceof Error ? error.message : "Failed to generate summary");
            setIsSummarizing(false);
        }
    };

    const handleActionSelect = (action: ResearchAction) => {
        setMessage(action.prompt);
    };

    const validateMessage = (msg: string): boolean => {
        if (!msg.trim()) {
            return false;
        }
        if (msg.length > 5000) {
            console.error("Message too long (max 5000 characters)");
            return false;
        }
        return true;
    };

    const handleSendMessage = async () => {
        if (!validateMessage(message)) return;

        // Check if this is the first message BEFORE adding it
        const isFirstMessage = messages.length === 0;
        console.log("[NewResearchPage] Is first message:", isFirstMessage);
        console.log("[NewResearchPage] Research name:", researchName);

        // Create user message
        const userMessage: Message = {
            id: `msg-${Date.now()}`,
            type: "user",
            content: message.trim(),
            timestamp: new Date(),
        };

        // Add user message to conversation
        setMessages((prev) => [...prev, userMessage]);
        setMessage("");
        setIsLoading(true);

        // Generate unique request ID
        const requestId = crypto.randomUUID();

        // Create assistant message placeholder
        const assistantMessageId = `msg-${Date.now() + 1}`;
        const assistantMessage: Message = {
            id: assistantMessageId,
            type: "assistant",
            content: "",
            timestamp: new Date(),
            isStreaming: true,
        };

        // Add assistant message placeholder
        setMessages((prev) => [...prev, assistantMessage]);

        try {
            // Ensure we have session ID and user ID
            if (!sessionId || !authedUser?.userID) {
                throw new Error("Session not initialized or user not authenticated");
            }

            // Start streaming from AgentCore
            const cleanup = await streamAgentEvents(
                requestId,
                userMessage.content,
                sessionId,
                authedUser.userID,
                (event: AgentEvent) => {
                    // Handle different event types
                    if (event.event_type === "response" && event.content) {
                        // Append response content to assistant message
                        setMessages((prev) =>
                            prev.map((msg) =>
                                msg.id === assistantMessageId
                                    ? { ...msg, content: msg.content + event.content }
                                    : msg
                            )
                        );
                    } else if (event.event_type === "complete") {
                        // Finalize message
                        setMessages((prev) =>
                            prev.map((msg) =>
                                msg.id === assistantMessageId ? { ...msg, isStreaming: false } : msg
                            )
                        );
                        setIsLoading(false);
                    } else if (event.event_type === "error") {
                        // Handle error event
                        setMessages((prev) =>
                            prev.map((msg) =>
                                msg.id === assistantMessageId
                                    ? {
                                          ...msg,
                                          content: `Error: ${event.error_message || "Unknown error occurred"}`,
                                          isStreaming: false,
                                          isError: true,
                                      }
                                    : msg
                            )
                        );
                        setIsLoading(false);
                    }
                },
                (error) => {
                    // Handle stream errors
                    console.error("Stream error:", error);
                    const errorMessage =
                        error instanceof Error
                            ? error.message
                            : "Failed to get response from agent";

                    setMessages((prev) =>
                        prev.map((msg) =>
                            msg.id === assistantMessageId
                                ? {
                                      ...msg,
                                      content: `Error: ${errorMessage}`,
                                      isStreaming: false,
                                      isError: true,
                                  }
                                : msg
                        )
                    );
                    setIsLoading(false);
                },
                // Only pass research name on first message (and only if it exists)
                isFirstMessage && researchName && researchName.trim()
                    ? researchName.trim()
                    : undefined
            );

            // Store cleanup function
            cleanupRef.current = cleanup;
        } catch (error) {
            console.error("Error starting stream:", error);
            const errorMessage = error instanceof Error ? error.message : "Failed to start stream";

            setMessages((prev) =>
                prev.map((msg) =>
                    msg.id === assistantMessageId
                        ? {
                              ...msg,
                              content: `Error: ${errorMessage}`,
                              isStreaming: false,
                              isError: true,
                          }
                        : msg
                )
            );
            setIsLoading(false);
        }
    };

    // Auto-scroll to bottom when messages update
    useEffect(() => {
        if (messagesEndRef.current) {
            messagesEndRef.current.scrollIntoView({ behavior: "smooth" });
        }
    }, [messages]);

    // Cleanup stream on component unmount
    useEffect(() => {
        return () => {
            if (cleanupRef.current) {
                cleanupRef.current();
                cleanupRef.current = null;
            }
        };
    }, []);

    const showEmptyState = messages.length === 0 && !isLoadingHistory;

    // Show loading state while fetching history
    if (isLoadingHistory) {
        return (
            <>
                <TopBar />
                <AppLayout
                    navigation={<Navigation activeHref="/research/new" />}
                    navigationOpen={navigationOpen}
                    onNavigationChange={({ detail }) => setNavigationOpen(detail.open)}
                    content={
                        <SpaceBetween size="l">
                            <BreadcrumbGroup items={BREADCRUMBS} />
                            <Header variant="h1">AI powered research - loading conversation</Header>

                            {/* Chat Container - same structure as main chat */}
                            <div
                                style={{
                                    backgroundColor: "white",
                                    borderRadius: "8px",
                                    border: "1px solid #e9ebed",
                                    height: "calc(100vh - 200px)",
                                    display: "flex",
                                    flexDirection: "column",
                                    overflow: "hidden",
                                }}
                            >
                                {/* Messages Area - matching the chat structure */}
                                <div
                                    style={{
                                        flex: 1,
                                        padding: "24px",
                                        overflowY: "auto",
                                    }}
                                >
                                    <Box textAlign="center" padding={{ vertical: "xxl" }}>
                                        <SpaceBetween size="l">
                                            <AIAssistantIcon isLoading={true} size="medium" />
                                            <div
                                                style={{
                                                    fontSize: "16px",
                                                    color: "#5f6b7a",
                                                    fontWeight: "500",
                                                }}
                                            >
                                                Loading conversation history...
                                            </div>
                                        </SpaceBetween>
                                    </Box>
                                </div>
                            </div>
                        </SpaceBetween>
                    }
                    contentType="cards"
                    tools={undefined}
                    toolsOpen={false}
                />
            </>
        );
    }

    return (
        <>
            <TopBar />
            <AppLayout
                navigation={<Navigation activeHref="/research/new" />}
                navigationOpen={navigationOpen}
                onNavigationChange={({ detail }) => setNavigationOpen(detail.open)}
                content={
                    <SpaceBetween size="l">
                        <BreadcrumbGroup items={BREADCRUMBS} />
                        <Header
                            variant="h1"
                            actions={
                                sessionStatus !== "completed" ? (
                                    <SpaceBetween direction="horizontal" size="xs">
                                        <Button
                                            onClick={handleToggleComplete}
                                            loading={isUpdatingStatus}
                                            disabled={isUpdatingStatus || isSummarizing}
                                        >
                                            Close
                                        </Button>
                                        <Button
                                            variant="primary"
                                            iconName="gen-ai"
                                            onClick={handleSummarizeAndComplete}
                                            loading={isSummarizing}
                                            disabled={
                                                isUpdatingStatus ||
                                                isSummarizing ||
                                                messages.length === 0
                                            }
                                        >
                                            Summarize & Complete
                                        </Button>
                                    </SpaceBetween>
                                ) : undefined
                            }
                        >
                            {researchName ||
                                (urlSessionId
                                    ? "AI powered research - conversation"
                                    : "AI powered research - new conversation")}
                        </Header>

                        {/* Error Banner */}
                        {historyError && (
                            <Alert
                                type="error"
                                dismissible
                                onDismiss={() => setHistoryError(null)}
                                action={<Button onClick={handleRetryLoadHistory}>Retry</Button>}
                            >
                                {historyError}
                            </Alert>
                        )}

                        {/* Chat Container */}
                        <div
                            style={{
                                backgroundColor: "white",
                                borderRadius: "8px",
                                border: "1px solid #e9ebed",
                                height: "calc(100vh - 200px)",
                                display: "flex",
                                flexDirection: "row",
                                overflow: "hidden",
                            }}
                        >
                            {/* Left Sidebar - Questions Navigation */}
                            {questionNavItems.length > 0 && (
                                <div
                                    style={{
                                        width: "240px",
                                        borderRight: "1px solid #e9ebed",
                                        backgroundColor: "transparent",
                                        display: "flex",
                                        flexDirection: "column",
                                        overflowY: "auto",
                                        flexShrink: 0,
                                    }}
                                >
                                    <div style={{ padding: "16px" }}>
                                        <div
                                            style={{
                                                fontSize: "14px",
                                                fontWeight: "600",
                                                color: "#000716",
                                                marginBottom: "12px",
                                                display: "flex",
                                                alignItems: "center",
                                                gap: "8px",
                                            }}
                                        >
                                            <span>Questions</span>
                                            <span
                                                style={{
                                                    fontSize: "12px",
                                                    fontWeight: "500",
                                                    color: "#ffffff",
                                                    background:
                                                        "linear-gradient(135deg, #7c3aed 0%, #4f46e5 100%)",
                                                    padding: "2px 8px",
                                                    borderRadius: "12px",
                                                }}
                                            >
                                                {questionNavItems.length}
                                            </span>
                                        </div>
                                        <div
                                            style={{
                                                display: "flex",
                                                flexDirection: "column",
                                                gap: "8px",
                                            }}
                                        >
                                            {questionNavItems.map((item, index) => (
                                                <div
                                                    key={item.id}
                                                    onClick={() => scrollToMessage(item.id)}
                                                    style={{
                                                        padding: "10px",
                                                        cursor: "pointer",
                                                        borderRadius: "6px",
                                                        background:
                                                            "linear-gradient(135deg, rgba(124, 58, 237, 0.05) 0%, rgba(79, 70, 229, 0.05) 100%)",
                                                        border: "1px solid transparent",
                                                        transition: "all 0.2s ease",
                                                        fontSize: "12px",
                                                        lineHeight: "1.4",
                                                    }}
                                                    onMouseEnter={(e) => {
                                                        e.currentTarget.style.background =
                                                            "linear-gradient(135deg, rgba(124, 58, 237, 0.1) 0%, rgba(79, 70, 229, 0.1) 100%)";
                                                        e.currentTarget.style.borderColor =
                                                            "rgba(124, 58, 237, 0.3)";
                                                        e.currentTarget.style.transform =
                                                            "translateX(4px)";
                                                    }}
                                                    onMouseLeave={(e) => {
                                                        e.currentTarget.style.background =
                                                            "linear-gradient(135deg, rgba(124, 58, 237, 0.05) 0%, rgba(79, 70, 229, 0.05) 100%)";
                                                        e.currentTarget.style.borderColor =
                                                            "transparent";
                                                        e.currentTarget.style.transform =
                                                            "translateX(0)";
                                                    }}
                                                    title={item.question}
                                                >
                                                    <div
                                                        style={{
                                                            fontSize: "10px",
                                                            fontWeight: "700",
                                                            color: "#ffffff",
                                                            background:
                                                                "linear-gradient(135deg, #7c3aed 0%, #4f46e5 100%)",
                                                            padding: "2px 6px",
                                                            borderRadius: "10px",
                                                            display: "inline-block",
                                                            marginBottom: "6px",
                                                        }}
                                                    >
                                                        Q{index + 1}
                                                    </div>
                                                    <div
                                                        style={{
                                                            color: "#5f6b7a",
                                                            wordBreak: "break-word",
                                                        }}
                                                    >
                                                        {item.truncated}
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                    </div>
                                </div>
                            )}

                            {/* Main Chat Area */}
                            <div
                                style={{
                                    flex: 1,
                                    display: "flex",
                                    flexDirection: "column",
                                }}
                            >
                                {/* Messages Area */}
                                <div
                                    style={{
                                        flex: 1,
                                        padding: "24px",
                                        overflowY: "auto",
                                    }}
                                >
                                    {showEmptyState ? (
                                        <AIAssistantPresentation
                                            onActionSelect={handleActionSelect}
                                        />
                                    ) : (
                                        <SpaceBetween size="l">
                                            {messages.map((msg) => (
                                                <div
                                                    key={msg.id}
                                                    ref={(el) => {
                                                        if (msg.type === "user") {
                                                            messageRefs.current[msg.id] = el;
                                                        }
                                                    }}
                                                >
                                                    {msg.type === "user" ? (
                                                        <ChatBubble
                                                            ariaLabel={`${authedUser?.userName || "User"} at ${msg.timestamp.toLocaleTimeString()}`}
                                                            type="outgoing"
                                                            avatar={
                                                                <Avatar
                                                                    ariaLabel={
                                                                        authedUser?.userName ||
                                                                        "User"
                                                                    }
                                                                    tooltipText={
                                                                        authedUser?.userName ||
                                                                        "User"
                                                                    }
                                                                    initials={
                                                                        authedUser?.userName
                                                                            ? authedUser.userName
                                                                                  .split(" ")
                                                                                  .map((n) =>
                                                                                      n.charAt(0)
                                                                                  )
                                                                                  .join("")
                                                                                  .toUpperCase()
                                                                                  .substring(0, 2)
                                                                            : "U"
                                                                    }
                                                                />
                                                            }
                                                        >
                                                            {msg.content}
                                                        </ChatBubble>
                                                    ) : msg.isStreaming && !msg.content ? (
                                                        <ChatBubble
                                                            ariaLabel={`AI assistant at ${msg.timestamp.toLocaleTimeString()}`}
                                                            type="incoming"
                                                            avatar={
                                                                <Avatar
                                                                    loading={true}
                                                                    color="gen-ai"
                                                                    iconName="gen-ai"
                                                                    ariaLabel="AI Research Assistant"
                                                                    tooltipText="AI Research Assistant"
                                                                />
                                                            }
                                                        >
                                                            {/* <LiveRegion> */}
                                                            <Box
                                                                margin={{ bottom: "xs", left: "l" }}
                                                                color="text-body-secondary"
                                                            >
                                                                Generating a response
                                                            </Box>
                                                            <LoadingBar variant="gen-ai" />
                                                            {/* </LiveRegion> */}
                                                        </ChatBubble>
                                                    ) : (
                                                        <ChatBubble
                                                            ariaLabel={`AI assistant at ${msg.timestamp.toLocaleTimeString()}`}
                                                            type="incoming"
                                                            actions={
                                                                !msg.isStreaming ? (
                                                                    <ButtonGroup
                                                                        ariaLabel="Chat bubble actions"
                                                                        variant="icon"
                                                                        items={[
                                                                            {
                                                                                type: "icon-button",
                                                                                id: "copy",
                                                                                iconName: "copy",
                                                                                text: "Copy",
                                                                                popoverFeedback: (
                                                                                    <StatusIndicator type="success">
                                                                                        Message
                                                                                        copied
                                                                                    </StatusIndicator>
                                                                                ),
                                                                            },
                                                                        ]}
                                                                    />
                                                                ) : undefined
                                                            }
                                                            avatar={
                                                                <Avatar
                                                                    loading={msg.isStreaming}
                                                                    color="gen-ai"
                                                                    iconName="gen-ai"
                                                                    ariaLabel="AI Research Assistant"
                                                                    tooltipText="AI Research Assistant"
                                                                />
                                                            }
                                                        >
                                                            <SpaceBetween size="xs">
                                                                <ReactMarkdown>
                                                                    {msg.content}
                                                                </ReactMarkdown>
                                                                {msg.isStreaming && (
                                                                    <LoadingBar variant="gen-ai" />
                                                                )}
                                                            </SpaceBetween>
                                                        </ChatBubble>
                                                    )}
                                                </div>
                                            ))}
                                            <div ref={messagesEndRef} />
                                        </SpaceBetween>
                                    )}
                                </div>

                                {/* Chat Input at bottom of main chat area */}
                                <div
                                    style={{
                                        borderTop: "1px solid #e9ebed",
                                        padding: "16px",
                                    }}
                                >
                                    <SpaceBetween size="xs">
                                        <div
                                            style={{
                                                display: "flex",
                                                gap: "8px",
                                                alignItems: "flex-end",
                                            }}
                                        >
                                            <div style={{ flex: 1 }}>
                                                <Textarea
                                                    value={message}
                                                    onChange={({ detail }) =>
                                                        setMessage(detail.value)
                                                    }
                                                    onKeyDown={(event) => {
                                                        if (
                                                            event.detail.key === "Enter" &&
                                                            !event.detail.shiftKey
                                                        ) {
                                                            event.preventDefault();
                                                            handleSendMessage();
                                                        }
                                                    }}
                                                    placeholder="Ask a question"
                                                    disabled={isLoading}
                                                    rows={1}
                                                />
                                            </div>
                                            <Button
                                                variant="primary"
                                                iconName="send"
                                                onClick={handleSendMessage}
                                                disabled={isLoading || !message.trim()}
                                                ariaLabel="Send message"
                                            />
                                        </div>
                                        <div
                                            style={{
                                                fontSize: "12px",
                                                color:
                                                    message.length > 5000 ? "#d91515" : "#5f6b7a",
                                                textAlign: "right",
                                            }}
                                        >
                                            {message.length} / 5000 characters
                                        </div>
                                    </SpaceBetween>
                                </div>
                            </div>
                        </div>
                    </SpaceBetween>
                }
                contentType="cards"
                toolsHide
            />
        </>
    );
}
