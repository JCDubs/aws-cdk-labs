/**
 * Small helpers the TypeScript notebooks share (run by the Deno kernel).
 *
 * The twin of labkit/__init__.py: who am I, run the CDK CLI, read stack outputs.
 * Import it from a lesson notebook with:
 *   import { whoami, cdk, readOutputs, recommendedContext } from "../../labkit/mod.ts";
 */
import { GetCallerIdentityCommand, STSClient } from "@aws-sdk/client-sts";
import { fromNodeProviderChain } from "@aws-sdk/credential-providers";

export const REPO_ROOT = new URL("..", import.meta.url).pathname.replace(/\/$/, "");
const CDK_CLI = `${REPO_ROOT}/node_modules/.bin/${Deno.build.os === "windows" ? "cdk.cmd" : "cdk"}`;

export function inCi(): boolean {
  return Deno.env.get("CI") === "true";
}

/** Print and return the AWS identity the notebook will deploy as. */
export async function whoami(): Promise<{ account: string; arn: string; region?: string }> {
  const client = new STSClient({ credentials: fromNodeProviderChain() });
  const identity = await client.send(new GetCallerIdentityCommand({}));
  const region = await client.config.region().catch(() => undefined);
  console.log(`Account: ${identity.Account}`);
  console.log(`Identity: ${identity.Arn}`);
  console.log(`Region: ${region ?? "NOT SET: set AWS_REGION or a region in your profile"}`);
  if (identity.Arn?.endsWith(":root")) {
    console.log("WARNING: you're signed in as the root user. Use an IAM Identity Center user instead.");
  }
  return { account: identity.Account!, arn: identity.Arn!, region };
}

/** The feature flags `cdk init` would put in cdk.json for this CDK version. */
export function recommendedContext(): Record<string, unknown> {
  const path = `${REPO_ROOT}/node_modules/aws-cdk-lib/recommended-feature-flags.json`;
  return JSON.parse(Deno.readTextFileSync(path));
}

/**
 * Run the repo's pinned CDK CLI and stream its output into the notebook.
 * `app` is a synthesised cloud assembly directory (what `app.synth()` wrote).
 * Throws if the command fails, so the notebook stops at the failing cell.
 */
export async function cdk(args: string[], options: { app?: string } = {}): Promise<void> {
  const fullArgs = options.app ? [...args, "--app", options.app] : args;
  console.log(`$ cdk ${fullArgs.join(" ")}`);
  const child = new Deno.Command(CDK_CLI, {
    args: fullArgs,
    stdout: "piped",
    stderr: "piped",
    env: { CDK_DISABLE_CLI_TELEMETRY: "true", FORCE_COLOR: "0" },
  }).spawn();
  // The CDK CLI writes progress to stderr. Show both streams, line by line,
  // through console.log so Jupyter captures them.
  const pump = async (stream: ReadableStream<Uint8Array>) => {
    let pending = "";
    for await (const chunk of stream.pipeThrough(new TextDecoderStream())) {
      const lines = (pending + chunk).split("\n");
      pending = lines.pop() ?? "";
      for (const line of lines) console.log(line);
    }
    if (pending) console.log(pending);
  };
  await Promise.all([pump(child.stdout), pump(child.stderr)]);
  const { code } = await child.status;
  if (code !== 0) throw new Error(`cdk ${args[0] ?? ""} failed with exit code ${code}`);
}

/** Read one stack's outputs from a `cdk deploy --outputs-file` file. */
export function readOutputs(path: string, stackName: string): Record<string, string> {
  return JSON.parse(Deno.readTextFileSync(path))[stackName];
}
