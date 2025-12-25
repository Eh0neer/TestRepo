ARG PY_VER=3.10-slim-bookworm

# if BUILDPLATFORM is null, set it to 'amd64' (or leave as is otherwise).
ARG BUILDPLATFORM=${BUILDPLATFORM:-amd64}
FROM --platform=${BUILDPLATFORM} node:18-bullseye-slim AS superset-node

ARG NPM_BUILD_CMD="build"

# Somehow we need python3 + build-essential on this side of the house to install node-gyp
RUN apt-get update -qq \
    && apt-get install \
        -yqq --no-install-recommends \
        build-essential \
        python3

ENV BUILD_CMD=${NPM_BUILD_CMD} \
    PUPPETEER_SKIP_DOWNLOAD=true
# NPM ci first, as to NOT invalidate previous steps except for when package.json changes

RUN --mount=type=bind,target=/frontend-mem-nag.sh,src=./docker/frontend-mem-nag.sh \
    /frontend-mem-nag.sh

WORKDIR /app/superset-frontend
RUN --mount=type=bind,target=./package.json,src=./frontend/package.json \
    --mount=type=bind,target=./package-lock.json,src=./frontend/package-lock.json \
    npm ci

# Runs the webpack build process
COPY frontend /app/superset-frontend
RUN npm run ${BUILD_CMD}


FROM apache/superset:4.0.1-py310
WORKDIR /app

USER root

RUN apt-get update -qq && apt-get install -yqq --no-install-recommends  wkhtmltopdf

USER superset

COPY --chown=superset:superset --from=superset-node /app/superset/static/assets superset/static/assets
COPY --chown=superset:superset frontend/package.json superset-frontend/

COPY --chown=superset:superset security superset/security_tusur
COPY --chown=superset:superset jinja superset/jinja_tusur
COPY --chown=superset:superset add_models superset/add_models_tusur
COPY --chown=superset:superset custom_api superset/custom_api

COPY --chown=superset:superset requirements.txt requirements.txt

RUN pip install -r requirements.txt

COPY --chown=superset:superset translations/ superset/translations/
COPY --chown=superset:superset assets/tusur superset/static/assets/images/tusur
