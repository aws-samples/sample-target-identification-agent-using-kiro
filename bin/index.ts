import * as dotenv from "dotenv";
import { App, Tags } from "aws-cdk-lib";
// @export {"deleteLines": 1}
import { PipelineStack } from "../lib/stacks/pipeline";
import { ApplicationStage } from "../lib/stage";

// Load environment variables from .env file
dotenv.config();

const app = new App({});

const projectId = app.node.tryGetContext("projectId");
if (projectId) Tags.of(app).add("projectId", projectId);

const stage = app.node.tryGetContext("stage") || "dev";
const account = app.node.tryGetContext("accounts")?.[stage];
const properties = {
    env: {
        account: account?.number,
        region: account?.region,
    },
};

// @export {"deleteLines": 4}
if (app.node.tryGetContext("pipeline") && stage === "dev") {
    // this stack must be named pipeline
    new PipelineStack(app, "pipeline", properties);
} else {
    new ApplicationStage(app, stage, properties);
    // @export {"deleteLines": 1}
}
app.synth();
