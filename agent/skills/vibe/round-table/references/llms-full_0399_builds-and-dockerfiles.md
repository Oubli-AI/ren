
## Builds and Dockerfiles

## Build process

LiveKit Cloud builds container images for your agents based on your code and Dockerfile, when you run `lk agent create` or `lk agent deploy`. This build occurs on the LiveKit Cloud build service. The process is as follows:

1. **Gather files:** The CLI prepares a build context from your working directory, which is the directory you run the command from. To use a different directory, pass it explicitly, for example `lk agent deploy /path/to/code`.
2. **Exclusions:** The build context excludes `.env.*` files and any files matched by `.dockerignore` or `.gitignore`.
3. **Upload:** The CLI uploads the prepared build context to the LiveKit Cloud build service.
4. **Build:** The build service uses your Dockerfile to create the container image, streaming logs to the CLI.

After the build is complete, deployment begins. See [Deploying new versions](https://docs.livekit.io/deploy/agents/managing-deployments.md#deploy) for more information.

To view build logs, see [Build logs](https://docs.livekit.io/deploy/agents/logs.md#build-logs).

### Build timeout

Builds have a maximum duration of 10 minutes. Builds exceeding this limit are terminated and the deployment fails.

### Build context size limit

The build context upload has a maximum size of 1 GB. If your build context exceeds this limit, the CLI returns an error similar to the following:

```
unable to deploy agent: multipart upload failed: failed to upload tarball:
400: Your proposed upload exceeds the maximum allowed size.

```

To reduce the size of your build context, add a `.dockerignore` or `.gitignore` file to exclude files that aren't needed for the build. Common sources of large build contexts include:

- Model weights or other large assets checked into the repository. Download these during the image build instead.
- Large datasets or media files used for testing or evaluation.
- Virtual environments (`.venv/`, `venv/`, `node_modules/`).

See the [templates section](#templates) for recommended `.dockerignore` files.

## Dockerfile

If your project has no Dockerfile, the LiveKit CLI creates one for you when you run `lk agent create`. The [templates at the end of this section](#templates) show the recommended setup for each project type.

To create your own Dockerfile or modify the templates, refer to the following requirements and best practices:

- **Base image**: Use a glibc-based image such as Debian or Ubuntu. Alpine (musl) is not supported.
  - LiveKit recommends using `-slim` images, which contain only the essential system packages for your runtime.
- **CA certificates**: The LiveKit SDKs need the system CA bundle to reach LiveKit Cloud. Slim Python base images include it. Slim Node base images don't, so the Node.js [template](#templates) installs `ca-certificates`. Without it, `Room.connect()` errors with `failed to retrieve region info`.
- **Unprivileged user**: Do not run as the root user.
- **Working directory**: Set an explicit `WORKDIR` (for example, `/app`).
- **Dependencies and caching**:
  - Copy lockfiles and manifests first, install dependencies, then copy the rest of the source to maximize cache reuse.
  - Pin versions and use lockfiles.
- **System packages and layers**:
  - Install required build tools up front.
  - Clean package lists (for example, `/var/lib/apt/lists`) to keep layers small.
- **Build time limit**: Keep total build duration under 10 minutes; long builds fail due to the [build timeout](#timeout).
- **Secrets and configuration**:
  - Do not copy `.env*` files or include secrets in the image.
  - Use LiveKit Cloud [secrets management](https://docs.livekit.io/deploy/agents/secrets.md) to inject any necessary secrets at runtime.
  - Do not set `LIVEKIT_URL`, `LIVEKIT_API_KEY`, or `LIVEKIT_API_SECRET` environment variables. These are injected at runtime by LiveKit Cloud.
- **Startup command**: Provide a fixed `ENTRYPOINT`/`CMD` that directly launches the agent using the `start` command, without backgrounding or wrapper scripts.

### Tips for Python projects

- Use the [uv](https://docs.astral.sh/uv/) package manager: This modern Rust-based package manager is faster than pip, and supports [lockfiles](https://docs.astral.sh/uv/concepts/projects/sync/).
- The recommended base image for uv-based projects is `ghcr.io/astral-sh/uv:python3.14-bookworm-slim` (or another Python version).
- The recommended base image for pip-based projects is `python:3.14-slim` (or another Python version).
- Check your `uv.lock` file into source control. This ensures everyone on your team is using the same dependencies.
- Install dependencies with `uv sync --locked`. This ensures that the dependencies in production always match your lockfile.
- Set `UV_COMPILE_BYTECODE=1` in your Dockerfile. This compiles Python source to bytecode during install, reducing agent cold-start time.

### Tips for Node.js projects

- Use the [pnpm](https://pnpm.io/) package manager: This modern package manager is faster and more efficient than npm, and it's the recommended way to manage Node.js dependencies.
- The recommended base image for pnpm-based projects is `node:24-slim` (or another Node.js version).

#### FFmpeg

The Agents framework for Node.js uses FFmpeg to decode local audio files, such as [background audio](https://docs.livekit.io/agents/multimodality/audio/background-audio.md) clips, and to encode session recordings. The `@livekit/agents` package depends on `@livekit/av`, which installs a prebuilt FFmpeg binary for your platform. Prebuilt binaries are available for the following platforms:

- Linux (x64 and arm64, glibc)
- macOS (x64 and arm64)
- Windows (x64)

The framework finds the FFmpeg binary in the following order:

1. The path in the `LIVEKIT_FFMPEG_PATH` environment variable, if set.
2. The prebuilt binary from `@livekit/av`.
3. `ffmpeg` on your `PATH`. The framework logs a warning when it uses this fallback.

Images based on glibc, such as `node:24-slim`, don't need FFmpeg installed. On other images, such as Alpine (musl), install FFmpeg or set `LIVEKIT_FFMPEG_PATH`.

### Templates

The following templates show the recommended Dockerfile and `.dockerignore` for Python and Node.js projects.

**Python**:

This template is offered for both [uv](https://docs.astral.sh/uv/) and [pip](https://pip.pypa.io/en/stable/).

It assumes that your agent entrypoint is in `agent.py`. You can modify this path as needed.

** Filename: `Dockerfile`**

```dockerfile
# syntax=docker/dockerfile:1

# Use the official UV Python base image with Python 3.14 on Debian Bookworm
# UV is a fast Python package manager that provides better performance than pip
# We use the slim variant to keep the image size smaller while still having essential tools
ARG PYTHON_VERSION=3.14
FROM ghcr.io/astral-sh/uv:python${PYTHON_VERSION}-bookworm-slim AS base

# Keeps Python from buffering stdout and stderr to avoid situations where
# the application crashes without emitting any logs due to buffering.
ENV PYTHONUNBUFFERED=1

# Compile Python source to bytecode (.pyc) during install so the first import
# doesn't pay the compilation cost. This reduces agent cold-start time at the
# expense of a slightly longer build.
ENV UV_COMPILE_BYTECODE=1

# --- Build stage ---
# Install dependencies, build native extensions, and prepare the application
FROM base AS build

# Install build dependencies required for Python packages with native extensions
# gcc: C compiler needed for building Python packages with C extensions
# g++: C++ compiler needed for building Python packages with C++ extensions
# python3-dev: Python development headers needed for compilation
# We clean up the apt cache after installation to keep the image size down
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    python3-dev \
  && rm -rf /var/lib/apt/lists/*

# Create a new directory for our application code
# And set it as the working directory
WORKDIR /app

# Copy just the dependency files first, for more efficient layer caching
COPY pyproject.toml uv.lock ./

# Install Python dependencies using UV's lock file
# --locked ensures we use exact versions from uv.lock for reproducible builds
# This creates a virtual environment and installs all dependencies
# Ensure your uv.lock file is checked in for consistency across environments
RUN uv sync --locked

# Copy all remaining application files into the container
# This includes source code, configuration files, and dependency specifications
# (Excludes files specified in .dockerignore)
COPY . .

# --- Production stage ---
# Build tools (gcc, g++, python3-dev) are not included in the final image
FROM base

# Create a non-privileged user that the app will run under.
# See https://docs.docker.com/build/building/best-practices/#user
ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/app" \
    --shell "/sbin/nologin" \
    --uid "${UID}" \
    appuser

WORKDIR /app

# Copy the application and virtual environment with correct ownership in a single layer
# This avoids expensive recursive chown and excludes build tools from the final image
COPY --from=build --chown=appuser:appuser /app /app

# Switch to the non-privileged user for all subsequent operations
# This improves security by not running as root
USER appuser

# Run the application using UV
# UV will activate the virtual environment and run the agent.
# The "start" command tells the worker to connect to LiveKit and begin waiting for jobs.
CMD ["uv", "run", "agent.py", "start"]

```

** Filename: `.dockerignore`**

```text
# Project tests
test/
tests/
eval/
evals/

# Python bytecode and artifacts
__pycache__/
*.py[cod]
*.pyo
*.pyd
*.egg-info/
dist/
build/

# Virtual environments
.venv/
venv/

# Caches and test output
.cache/
.pytest_cache/
.ruff_cache/
coverage/

# Logs and temp files
*.log
*.gz
*.tgz
.tmp
.cache

# Environment variables
.env
.env.*

# VCS, editor, OS
.git
.gitignore
.gitattributes
.github/
.idea/
.vscode/
.DS_Store

# Project docs and misc
README.md
CONTRIBUTING.md
LICENSE

# Coding agent files
.claude/
.codex/
.cursor/
.windsurf/
.gemini/
.cline/
.clinerules
.clinerules/
.aider*
.cursorrules
.cursorignore
.cursorindexingignore
.clineignore
.codeiumignore
.geminiignore
.windsurfrules
CLAUDE.md
AGENTS.md
GEMINI.md
.github/copilot-instructions.md
.github/personal-instructions.md
.github/instructions/

```

** Filename: `Dockerfile`**

```dockerfile
# syntax=docker/dockerfile:1

# Use the official Python base image with Python 3.14
# We use the slim variant to keep the image size smaller while still having essential tools
ARG PYTHON_VERSION=3.14
FROM python:${PYTHON_VERSION}-slim AS base

# Keeps Python from buffering stdout and stderr to avoid situations where
# the application crashes without emitting any logs due to buffering.
ENV PYTHONUNBUFFERED=1

# Disable pip version check to speed up builds
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

# --- Build stage ---
# Install dependencies, build native extensions, and prepare the application
FROM base AS build

# Install build dependencies required for Python packages with native extensions
# gcc: C compiler needed for building Python packages with C extensions
# g++: C++ compiler needed for building Python packages with C++ extensions
# python3-dev: Python development headers needed for compilation
# We clean up the apt cache after installation to keep the image size down
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    python3-dev \
  && rm -rf /var/lib/apt/lists/*

# Create a new directory for our application code
# And set it as the working directory
WORKDIR /app

# Copy just the dependency files first, for more efficient layer caching
COPY requirements.txt ./

# Create a virtual environment and install Python dependencies
# The venv keeps dependencies in /app so they can be copied to the production stage
RUN python -m venv .venv
ENV PATH="/app/.venv/bin:$PATH"
RUN pip install --no-cache-dir -r requirements.txt

# Copy all remaining application files into the container
# This includes source code, configuration files, and dependency specifications
# (Excludes files specified in .dockerignore)
COPY . .

# --- Production stage ---
# Build tools (gcc, g++, python3-dev) are not included in the final image
FROM base

# Create a non-privileged user that the app will run under.
# See https://docs.docker.com/build/building/best-practices/#user
ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/app" \
    --shell "/sbin/nologin" \
    --uid "${UID}" \
    appuser

WORKDIR /app

# Copy the application and virtual environment with correct ownership in a single layer
# This avoids expensive recursive chown and excludes build tools from the final image
COPY --from=build --chown=appuser:appuser /app /app

# Activate virtual environment
ENV PATH="/app/.venv/bin:$PATH"

# Switch to the non-privileged user for all subsequent operations
# This improves security by not running as root
USER appuser

# Run the application
# The "start" command tells the worker to connect to LiveKit and begin waiting for jobs.
CMD ["python", "agent.py", "start"]

```

** Filename: `.dockerignore`**

```text
# Project tests
test/
tests/
eval/
evals/

# Python bytecode and artifacts
__pycache__/
*.py[cod]
*.pyo
*.pyd
*.egg-info/
dist/
build/

# Virtual environments
.venv/
venv/

# Caches and test output
.cache/
.pytest_cache/
.ruff_cache/
coverage/

# Logs and temp files
*.log
*.gz
*.tgz
.tmp
.cache

# Environment variables
.env
.env.*

# VCS, editor, OS
.git
.gitignore
.gitattributes
.github/
.idea/
.vscode/
.DS_Store

# Project docs and misc
README.md
CONTRIBUTING.md
LICENSE

# Coding agent files
.claude/
.codex/
.cursor/
.windsurf/
.gemini/
.cline/
.clinerules
.clinerules/
.aider*
.cursorrules
.cursorignore
.cursorindexingignore
.clineignore
.codeiumignore
.geminiignore
.windsurfrules
CLAUDE.md
AGENTS.md
GEMINI.md
.github/copilot-instructions.md
.github/personal-instructions.md
.github/instructions/

```

---

**Node.js**:

This template uses [pnpm](https://pnpm.io/) and TypeScript but can be modified for other environments.

The Dockerfile assumes that your project contains a `start` script that runs your entrypoint. See the `package.json` file template for an example.

** Filename: `Dockerfile`**

```dockerfile
# syntax=docker/dockerfile:1

# Use the official Node.js v24 base image
# We use the slim variant to keep the image size smaller while still having essential tools
ARG NODE_VERSION=24
FROM node:${NODE_VERSION}-slim AS base

# Configure pnpm installation directory and ensure it is on PATH
ENV PNPM_HOME="/pnpm"
ENV PATH="$PNPM_HOME:$PATH"

# Install ca-certificates (the system CA bundle used for TLS), then clean
# the apt cache. Required by the LiveKit SDK: the native Rust core reads
# the system trust store at runtime, which the slim base image doesn't ship.
# --no-install-recommends keeps the image minimal.
RUN apt-get update -qq && apt-get install --no-install-recommends -y ca-certificates && rm -rf /var/lib/apt/lists/*

# Pin pnpm version for reproducible builds
RUN npm install -g pnpm@10

# --- Build stage ---
# Install dependencies, build the project, and prepare production assets
FROM base AS build

# Create a new directory for our application code
# And set it as the working directory
WORKDIR /app

# Copy just the dependency files first, for more efficient layer caching
COPY package.json pnpm-lock.yaml ./

# Install dependencies using pnpm
# --frozen-lockfile ensures we use exact versions from pnpm-lock.yaml for reproducible builds
RUN pnpm install --frozen-lockfile

# Copy all remaining application files into the container
# This includes source code, configuration files, and dependency specifications
# (Excludes files specified in .dockerignore)
COPY . .

# Remove dev dependencies for a leaner production image
RUN pnpm prune --prod

# --- Production stage ---
FROM base

# Create a non-privileged user that the app will run under
# See https://docs.docker.com/build/building/best-practices/#user
ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/app" \
    --shell "/sbin/nologin" \
    --uid "${UID}" \
    appuser

WORKDIR /app

# Copy the built application with correct ownership in a single layer
# This avoids expensive recursive chown operations on node_modules
COPY --from=build --chown=appuser:appuser /app /app

USER appuser

# Set Node.js to production mode
ENV NODE_ENV=production

# Run the application
# The "start" command tells the worker to connect to LiveKit and begin waiting for jobs.
# Your package.json must contain a "start" script, such as `"start": "node src/agent.ts start"`
CMD [ "pnpm", "start" ]

```

** Filename: `.dockerignore`**

```text
# Project tests
**/*.test.ts
**/*.spec.ts
__tests__/
tests/
evals/

# Node.js dependencies
node_modules
npm-debug.log
yarn-error.log
pnpm-debug.log

# Build outputs
dist/
build/
coverage/

# Logs and temp files
*.log
*.gz
*.tgz
.tmp
.cache

# Environment variables
.env
.env.*

# VCS, editor, OS
.git
.gitignore
.gitattributes
.github/
.idea/
.vscode/
.DS_Store

# Project docs and misc
README.md
CONTRIBUTING.md
LICENSE

# Coding agent files
.claude/
.codex/
.cursor/
.windsurf/
.gemini/
.cline/
.clinerules
.clinerules/
.aider*
.cursorrules
.cursorignore
.cursorindexingignore
.clineignore
.codeiumignore
.geminiignore
.windsurfrules
CLAUDE.md
AGENTS.md
GEMINI.md
.github/copilot-instructions.md
.github/personal-instructions.md
.github/instructions/

```

** Filename: `package.json`**

```json
{
  "scripts": {
    // ... other scripts ...
    "start": "node src/agent.ts start"
  },
  // ... other config ...
}

```

## Bring your own container

Instead of uploading a build context for LiveKit Cloud to build, you can build the image yourself and upload it when creating or deploying an agent. This is useful if the build requires private dependencies, build-time credentials, or other steps that can't run on the LiveKit Cloud build service.

> ℹ️ **Enterprise only**
> 
> Uploading a prebuilt container is only available on the Enterprise plan. To enable it for your project, [contact the sales team](https://livekit.io/contact-sales).

Your image must still follow the [Dockerfile](#dockerfile) requirements and best practices, including using an unprivileged user, a fixed startup command, and no `LIVEKIT_URL`, `LIVEKIT_API_KEY`, or `LIVEKIT_API_SECRET` environment variables. Inject runtime secrets with LiveKit Cloud [secrets management](https://docs.livekit.io/deploy/agents/secrets.md).

### Upload a local image

Pass a local image reference with `--image`. The CLI uploads the image to LiveKit Cloud:

```shell
lk agent create --image localImage:tag
lk agent deploy --image localImage:tag

```

### Upload an image tarball

Pass a Docker image tarball with `--image-tar`:

```shell
lk agent create --image-tar ./image.tar
lk agent deploy --image-tar ./image.tar

```

Create a tarball from a local image with `docker save`:

```shell
docker save localImage:tag -o image.tar

```

---

#### Private Links

---

## Private Links

## Overview

Private Links let a deployed LiveKit Cloud agent connect to a service running inside your own cloud network, such as a database, cache, or internal API, without exposing that service to the public internet. The connection runs over your cloud provider's native private connectivity: [AWS PrivateLink](https://docs.aws.amazon.com/vpc/latest/privatelink/what-is-privatelink.html) or [Azure Private Link](https://learn.microsoft.com/en-us/azure/private-link/private-link-overview).

You keep control of access on your side: LiveKit connects through a cloud principal (an identity) you explicitly authorize, and you approve the connection from your own AWS or Azure account, where you can also revoke it later. Once the link is healthy, your agent reaches the service through a generated `*.link` hostname that resolves only from within the agent runtime.

Use Private Links when your agent needs a private service that can't be reached over the public internet, such as one of the following:

- A managed database or cache (for example, Amazon RDS, Azure Managed Redis) with no public endpoint.
- An internal API or microservice that lives inside your VPC.
- A service subject to data-residency or compliance requirements that prohibit public exposure.

For Private Links pricing information, see the [Pricing page](https://livekit.com/pricing/).

## How it works

You expose the target service behind an endpoint service in your cloud account, authorize LiveKit to connect, and create a link in LiveKit that points at that endpoint. After you approve the connection request, LiveKit provisions its side and your agent connects through the private link.

When you create a link, LiveKit provisions a gateway in a LiveKit-managed VPC in the same cloud region as your resource. Your agent connects to a generated `*.link` hostname that resolves only from within the agent runtime. That traffic travels through an encrypted WireGuard tunnel to the gateway, enters your network over AWS PrivateLink or Azure Private Link, and reaches your service through your load balancer. Your resource is never exposed to the public internet, and you approve the connection only once.

The following diagram is illustrative and describes the Private Links path for AWS:

![Describes the Private Links path for AWS](/images/diagrams/private-links-aws.png)

## Supported providers and regions

Private Links support two cloud providers: AWS, over AWS PrivateLink, and Azure, over Azure Private Link in the following regions:

**AWS**:

| Region | AWS region | Supported Availability Zone ID |
| --- | --- | --- |
| US East | `us-east-1` | `use1-az1` |
| US West | `us-west-2` | `usw2-az2` |
| EU Central | `eu-central-1` | `euc1-az2` |

Your endpoint service must be available in the supported Availability Zone for its AWS region. To learn more, see [Set up a private link on AWS](https://docs.livekit.io/deploy/agents/private-links/aws.md#prerequisites).

---

**Azure**:

| Region | Azure region |
| --- | --- |
| East US | `eastus` |
| West US | `westus` |
| Belgium Central | `belgiumcentral` |
| UK South | `uksouth` |

Azure private endpoints are zone agnostic, so there's no Availability Zone requirement for Azure.

Private Links are available for agents deployed to the following regions:

| Region code | Geographic location |
| --- | --- |
| `us-east` | Ashburn, Virginia, USA |
| `eu-central` | Frankfurt, Germany |

If your region isn't listed, [contact LiveKit support](https://cloud.livekit.io) to request availability.

## Set up a private link

Set up a private link using the following steps:

1. Expose your target service behind an endpoint service.
2. Authorize LiveKit's cloud principal to connect to it.
3. Create the link in LiveKit, specifying the [LiveKit agent region](https://docs.livekit.io/deploy/admin/regions/endpoints.md#agent-deployments) and the target port.
4. Approve the pending connection request through your endpoint service provider.
5. Wait for the link to report a `HEALTHY` status, then connect from your agent using the generated `*.link` hostname.

Setup varies by cloud provider. Use the following guides to set up a private link for your provider:

- **[Set up on AWS](https://docs.livekit.io/deploy/agents/private-links/aws.md)**: Connect through AWS PrivateLink using a Network Load Balancer endpoint service.

- **[Set up on Azure](https://docs.livekit.io/deploy/agents/private-links/azure.md)**: Connect through Azure Private Link using a Private Link Service.

## Limitations

- Connections must be TCP secured with TLS, and must negotiate TLS before sending any data. Protocols that begin with a standard TLS handshake, such as PostgreSQL, work without changes. Insecure TCP and general UDP traffic aren't supported.
- Your agent must run in the same LiveKit region as the private link.
- The `*.link` hostname resolves only from within a deployed agent, not from your local machine.
- Each link exposes a single TCP port. Create a separate link for each port you need to reach.
- Your agent opens the connection to your service and can both send and receive data over it (for example, query a database and read the result). Your service can't open a connection back to your agent.
- The connection requires manual approval on your side before it becomes active.
- Private Links are immutable. You can't edit a link after you create it. To change one, create a replacement link and delete the old one.
- Each project supports up to 3 private links per agent deployment region. To request more for a project, [contact LiveKit support](https://cloud.livekit.io).

## Additional resources

The following additional resources are available to help you monitor and manage Private Links.

- **[Monitor and manage Private Links](https://docs.livekit.io/deploy/agents/private-links/monitoring.md)**: Check link status and manage links programmatically.

- **[Private Links CLI reference](https://docs.livekit.io/reference/developer-tools/livekit-cli/agent/deployment/private-links.md)**: Reference for the private link commands in the LiveKit CLI.

- **[Private Links API](https://docs.livekit.io/reference/agents/private-links-api.md)**: Reference for the Private Links API methods and types.
