import { Box, Button, Modal, SpaceBetween } from "@cloudscape-design/components";

interface AboutModalProps {
    visible: boolean;
    onDismiss: () => void;
    appName?: string;
}

const AboutModal = ({ visible, onDismiss, appName = "Demo" }: AboutModalProps) => {
    return (
        <Modal
            visible={visible}
            onDismiss={onDismiss}
            size="small"
            header={appName}
            footer={
                <Box float="right">
                    <Button variant="primary" onClick={onDismiss}>
                        Close
                    </Button>
                </Box>
            }
        >
            <SpaceBetween size="xxxs" alignItems={"center"}>
                <Box>Version: {import.meta.env.VITE_BUILD_NUMBER || "0.0.0"}</Box>
                {import.meta.env.VITE_BUILD_TIMESTAMP && (
                    <Box variant={"small"}>Deployed {import.meta.env.VITE_BUILD_TIMESTAMP}</Box>
                )}
                <Box>Environment: {import.meta.env.VITE_ENVIRONMENT}</Box>
                <Box>Region: {import.meta.env.VITE_REGION}</Box>
            </SpaceBetween>
        </Modal>
    );
};

export default AboutModal;
