---
Title: ACR Build vs. Oryx Build
Date: 2026-12-28 00:00
Category: Computer Science
Tags: cs, azure, docker, containers, tech-notes
Slug: acr-build-vs-oryx-build
Status: published
---

**`az acr build` turns your Dockerfile into a container image, while Oryx turns your source code into files that Azure App Service runs on an image of its own.** Both builds happen in Azure, so you don't need Docker on your machine. *ACR* is Azure Container Registry, which stores images, and its build service is *ACR Tasks*. *Oryx* is the open-source build system that App Service on Linux uses. See the [ACR Tasks documentation](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-tasks-overview) and the [Oryx repository](https://github.com/microsoft/Oryx).

## What problem do they solve?

You have a small Flask app in `my-app/`, with two files: `app.py` and `requirements.txt`. That isn't enough to run it on a server. It also needs an operating system, Python, the packages listed in `requirements.txt`, and a command that starts it.

The two builds differ in who supplies those parts. With `az acr build`, you describe all of them in a Dockerfile. With Oryx, you supply the code and the list of packages, and App Service supplies the rest.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-28-acr-build-vs-oryx-build/who_supplies_what.svg" width="760" height="470" class="zoomable" style="display: block; margin: 0 auto" alt="The same Flask app built two ways. With az acr build, app.py, requirements.txt, and a Dockerfile become one image that holds the start command, code, packages, Python, and operating system. With Oryx, app.py and requirements.txt become an archive with the code and packages, and App Service supplies the start command, Python, and operating system.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> The green parts are yours to change and to keep up to date. Oryx leaves you fewer of them.</figcaption>
</figure>

## How do I build with `az acr build`?

Add a `Dockerfile` to `my-app/`:

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["gunicorn", "--bind=0.0.0.0:8000", "app:app"]
```

Here `requirements.txt` lists `flask` and `gunicorn`, the server that runs the app. From `my-app/`, start the build:

```bash
az acr build --registry myregistry --image my-app:1.0 .
```

This uploads the folder, builds the image in Azure, and [pushes it to the registry](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-tutorial-quick-task). App Service, Container Apps, or any other service that can pull from the registry can then run `myregistry.azurecr.io/my-app:1.0`.

## How do I build with Oryx?

You don't call Oryx yourself. For a web app that already exists with a Python runtime, turn on the build, then deploy the source code as a ZIP file:

```bash
az webapp config appsettings set \
  --resource-group my-group --name my-app \
  --settings SCM_DO_BUILD_DURING_DEPLOYMENT=true

zip -r ../my-app.zip . -x ".venv/*"
az webapp deploy \
  --resource-group my-group --name my-app \
  --src-path ../my-app.zip --type zip
```

Oryx sees `requirements.txt`, decides that this is a Python app, and installs the packages into a virtual environment. You can watch it work without Azure, because its build image is public. These lines are from a local run of version 0.2.20261221.1 on `my-app/`:

```text
Detected following platforms:
  python: 3.12.16
...
Creating virtual environment...
Activating virtual environment...
Running pip install...
```

The result isn't an image. For Python, App Service stores it as a compressed archive in `/home/site/wwwroot`. Every time the container starts, a second script unpacks the archive, [looks for an app it recognizes](https://learn.microsoft.com/en-us/azure/app-service/configure-language-python#container-startup-process), such as Django or Flask, and writes the start command:

```text
Detected an app based on Flask
Generating `gunicorn` command for 'app:app'
```

## What happens when the app restarts?

Neither build runs again. App Service starts a new container, and what it has to repeat depends on how you built the app:

- **With an image**, App Service [checks the registry and downloads only the layers that changed](https://learn.microsoft.com/en-us/azure/app-service/configure-custom-container#learn-how-container-images-are-stored), then runs `CMD`. On a new machine, for example when you scale out, it downloads every layer.
- **With Oryx**, the startup script unpacks the archive, finds the app, and starts it. The more packages you have, the longer unpacking takes, at every start.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-28-acr-build-vs-oryx-build/release_and_restart.svg" width="760" height="350" class="zoomable" style="display: block; margin: 0 auto" alt="Steps that run once per release and steps that run at every start. With az acr build, a release uploads the code, runs the Docker build, and pushes the image; every start downloads the layers that changed and runs CMD, and a new machine downloads the whole image. With Oryx, a release uploads the ZIP, runs pip install, and packs an archive; every start unpacks the archive, finds the app, and starts Gunicorn, also on a new machine.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 2.</strong> Slow steps on the left delay a release. Slow steps on the right delay every restart.</figcaption>
</figure>

A release restarts the app once: when you point it at the new image, or [after the ZIP file is deployed](https://learn.microsoft.com/en-us/azure/app-service/deploy-zip#deploy-a-zip-package). The app also restarts whenever you [change an app setting](https://learn.microsoft.com/en-us/azure/app-service/configure-common#configure-app-settings). If *Always On* is off, it is unloaded after 20 minutes without requests, and the next visitor waits for a start.

App Service waits [230 seconds by default](https://learn.microsoft.com/en-us/azure/app-service/reference-app-settings) for the container to respond. After that, the start fails and is tried again, and visitors can get 503 errors. If your app needs longer, raise `WEBSITES_CONTAINER_START_TIME_LIMIT`, up to 1800 seconds.

## How do they compare?

| | `az acr build` | Oryx on App Service |
| --- | --- | --- |
| You write | A Dockerfile | Nothing extra, if your app follows the conventions |
| You get | An image in your registry | An archive in `/home/site/wwwroot` |
| Runs on | Any service that can pull the image | App Service |
| System packages | Any, with `RUN apt-get install` | Those in the built-in image |
| Python updates | You rebuild the image | [App Service updates the patch version](https://learn.microsoft.com/en-us/azure/app-service/language-support-policy) |
| Staging and production | Can run the same image | Each deployment runs its own build |

## What should I watch out for?

- **A ZIP deployment doesn't build by default.** App Service [assumes the ZIP is ready to run](https://learn.microsoft.com/en-us/azure/app-service/deploy-zip#enable-build-automation-for-zip-deploy), so nothing installs the packages in `requirements.txt`. Set `SCM_DO_BUILD_DURING_DEPLOYMENT=true` first.
- **Oryx ignores your Dockerfile.** In the local run, adding one to `my-app/` changed nothing except that it was copied along with the code. To use it, build an image.
- **System packages installed during an Oryx build don't reach your app.** Oryx runs in [a different container from the app](https://learn.microsoft.com/en-us/azure/app-service/configure-language-python#customize-build-automation), so `apt-get install` in `PRE_BUILD_COMMAND` only helps the build itself. If the running app needs the package, use a Dockerfile.
- **App Service only finds apps that follow its conventions.** For Flask, that means an object called `app` in `app.py` or `application.py`. If yours has another name, set a [startup command](https://learn.microsoft.com/en-us/azure/app-service/configure-language-python#customize-startup-command). Otherwise you see App Service's default page instead of your app.
- **App Service expects a custom image to listen on port 80.** The Dockerfile above uses 8000, so [set `WEBSITES_PORT=8000`](https://learn.microsoft.com/en-us/azure/app-service/configure-custom-container#configure-port-number) on the web app.
- **An image gets no updates until you rebuild it.** `az acr build` runs once. To rebuild when `python:3.12-slim` changes, create a task with `az acr task create`, which [tracks the base image](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-tasks-base-images).
- **ACR Tasks may not run on free Azure credits.** As of December 2026, Microsoft has [paused them there](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-tasks-overview). Build with Docker on your machine and push the image instead.

## Which should I use?

Start with Oryx if you deploy to App Service, your language is one of its built-in runtimes, and you need no extra system packages. There is less to write and less to keep up to date.

Use `az acr build` if you already have a Dockerfile, need a system package, want to test and release the same image, or might run the app somewhere other than App Service. You then also pay for the [registry and the build time](https://azure.microsoft.com/en-us/pricing/details/container-registry/). To pin the exact image you tested, deploy it by its [manifest digest]({filename}/tech-notes/2026-08-01-manifest-digest.md).

If you want an image but no Dockerfile, [`az containerapp up`](https://learn.microsoft.com/en-us/azure/container-apps/containerapp-up) can build one from Python, Node.js, .NET, or PHP source code.
