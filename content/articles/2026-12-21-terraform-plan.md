---
Title: How Terraform Plans Changes
Date: 2026-12-21 07:00
Category: Computer Science
Tags: cs, terraform, docker
Slug: terraform-plan
Status: published
---

[TOC]

`terraform plan` is the command that makes Terraform safe to use: before anything changes, it lists what will be created, updated, replaced, or destroyed. In this post we are going to look at how Terraform arrives at that list, and in which order it carries it out, using a small stack of Docker containers that runs on a laptop. Along the way, we are going to see where a plan can surprise us: replacements, renamed resources, changes made by hand, and plans that go stale.

The [Terraform tech note]({filename}/tech-notes/2026-12-21-terraform.md) introduces providers, resources, the state file, and the `init`, `plan`, `apply` loop. Here we build on it.

!!! note
    Everything here was run with Terraform 1.17.3, version 4.7.0 of the [Docker provider](https://registry.terraform.io/providers/kreuzwerker/docker/latest/docs), and Docker Engine 28.0.4. Container and image IDs in the output are shortened.

# The Example Stack

Our stack has five resources: a Docker network `app`, the images `redis:8-alpine` and `nginx:1.29`, a Redis container `cache`, and an nginx container `web` on port 8080. Both containers join the network. `web` gets an environment variable `CACHE_HOST` with the name of the Redis container. nginx ignores it, but a real application would use it to find Redis, and for Terraform the reference is what matters.

```hcl
terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 4.7"
    }
  }
}

provider "docker" {}

resource "docker_network" "app" {
  name = "app"
}

resource "docker_image" "nginx" {
  name = "nginx:1.29"
}

resource "docker_image" "redis" {
  name = "redis:8-alpine"
}

resource "docker_container" "cache" {
  name  = "cache"
  image = docker_image.redis.image_id

  networks_advanced {
    name = docker_network.app.name
  }
}

resource "docker_container" "web" {
  name  = "web"
  image = docker_image.nginx.image_id
  env   = ["CACHE_HOST=${docker_container.cache.name}"]

  networks_advanced {
    name = docker_network.app.name
  }

  ports {
    internal = 80
    external = 8080
  }
}
```

The file is also available as [main.tf]({static}/code/2026-12-21-terraform-plan/main.tf). After `terraform init` and `terraform apply`, `curl localhost:8080` returns the nginx welcome page.

# What Goes Into a Plan

A plan has three inputs: the **configuration** (our `.tf` files), the **state** (`terraform.tfstate`, which links each resource address to the ID of a real object), and the **real objects** themselves, which Terraform reads through the provider. From them, Terraform builds a plan in three steps:

1. **Refresh.** For every object in the state, Terraform asks the provider for its current attributes. In the words of the [state documentation](https://developer.hashicorp.com/terraform/language/state), "Prior to any operation, Terraform does a refresh to update the state with the real infrastructure."
2. **Compare.** For every resource address, Terraform compares the configuration with the refreshed state and picks an action, as in the table below.
3. **Order.** Terraform puts the actions into a dependency graph, which decides what can run at the same time and what has to wait.

| Address | <span style="word-break: normal">Action</span> | Symbol |
| --- | --- | --- |
| In the configuration, not in the state | <span style="word-break: normal">Create</span> | `+` |
| In the state, not in the configuration | <span style="word-break: normal">Destroy</span> | `-` |
| In both, with equal attributes | <span style="word-break: normal">Nothing</span> | |
| In both, with attributes the provider can change in place | <span style="word-break: normal">Update</span> | `~` |
| In both, with an attribute the provider can't change in place | <span style="word-break: normal">Replace</span> | `-/+` or `+/-` |

Two things in this table don't come from our configuration. The provider decides which attributes can change in place, and the address decides which object is which. We are going to come back to both.

# The Dependency Graph

## Implicit Dependencies

We never told Terraform in which order to create things. It works the order out from references: [an expression that refers to another resource](https://developer.hashicorp.com/terraform/language/expressions/references) creates an implicit dependency between the two. `cache` refers to the Redis image and the network, and `web` refers to the nginx image, the network, and `cache`. `terraform graph` prints the result in the DOT language:

```bash
terraform graph
```

```text
digraph G {
  rankdir = "RL";
  node [shape = rect, fontname = "sans-serif"];
  "docker_container.cache" [label="docker_container.cache"];
  "docker_container.web" [label="docker_container.web"];
  "docker_image.nginx" [label="docker_image.nginx"];
  "docker_image.redis" [label="docker_image.redis"];
  "docker_network.app" [label="docker_network.app"];
  "docker_container.cache" -> "docker_image.redis";
  "docker_container.cache" -> "docker_network.app";
  "docker_container.web" -> "docker_container.cache";
  "docker_container.web" -> "docker_image.nginx";
}
```

An edge `A -> B` means that A depends on B. The edge from `web` to the network is missing, even though `web` refers to the network. `web` already waits for `cache`, which waits for the network, so that edge adds nothing to the order, and `terraform graph` leaves it out. Removing the `CACHE_HOST` line brings it back. See **Figure 1** below for the same graph, with the arrows pointing the other way: from what must exist first to what needs it.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-21-terraform-plan/dependency_graph.svg" width="760" height="340" class="zoomable" style="display: block; margin: 0 auto" alt="Five resources. docker_network.app, docker_image.redis, and docker_image.nginx depend on nothing. Arrows lead from docker_network.app and docker_image.redis to docker_container.cache, and from docker_container.cache and docker_image.nginx to docker_container.web. A dashed arrow from docker_network.app to docker_container.web marks the dependency that terraform graph leaves out, because it is implied through cache.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Dependency graph of the example stack</figcaption>
</figure>

When a dependency doesn't show up in any reference, for example because the application in `web` has the address of Redis written into its own code, the [`depends_on`](https://developer.hashicorp.com/terraform/language/meta-arguments/depends_on) meta-argument declares it explicitly. The documentation recommends it only as a last resort.

## Walking the Graph

`terraform apply` walks the graph, and, as the [graph documentation](https://developer.hashicorp.com/terraform/internals/graph) says, "a node is walked as soon as all of its dependencies are walked." Here is the apply log for our stack:

```text
docker_image.redis: Creating...
docker_network.app: Creating...
docker_image.nginx: Creating...
docker_network.app: Creation complete after 2s [id=8f7299cdf8bc…]
docker_image.redis: Creation complete after 6s [id=sha256:7c001f908c1f…]
docker_container.cache: Creating...
docker_container.cache: Creation complete after 0s [id=0fa40967fa93…]
docker_image.nginx: Creation complete after 9s [id=sha256:1881968aff6f…]
docker_container.web: Creating...
docker_container.web: Creation complete after 1s [id=6dcd490caa9d…]

Apply complete! Resources: 5 added, 0 changed, 0 destroyed.
```

The network and both images start at once, since they depend on nothing. `cache` starts as soon as the Redis image and the network are ready, while nginx is still being pulled. `web` waits for both its image and `cache`. Terraform works on up to 10 nodes at the same time, a limit that the [`-parallelism`](https://developer.hashicorp.com/terraform/cli/commands/apply) option changes.

# Update or Replace?

## Who Decides

Let's give `web` a restart policy, by adding `restart = "on-failure"` to its block. The plan updates the container in place:

```text
  # docker_container.web will be updated in-place
  ~ resource "docker_container" "web" {
        id                                          = "6eab5c910478…"
        name                                        = "web"
      ~ restart                                     = "no" -> "on-failure"
        # (50 unchanged attributes hidden)

        # (2 unchanged blocks hidden)
    }

Plan: 0 to add, 1 to change, 0 to destroy.
```

Now, let's undo that and move `web` to port 8081 instead. This time the plan replaces the container:

```text
  # docker_container.web must be replaced
-/+ resource "docker_container" "web" {
      …
      ~ ports {
          ~ external = 8080 -> 8081 # forces replacement
            # (3 unchanged attributes hidden)
        }
    }

Plan: 1 to add, 0 to change, 1 to destroy.
```

The difference doesn't come from Terraform. Each provider declares, attribute by attribute, which changes its API can make to an existing object. Docker can change the restart policy of a running container, but not its published ports, so the Docker provider marks a change to `ports` as one that forces replacement, and the plan says so next to the line that causes it.

We can also ask for a replacement when nothing has changed, for example when a container is in a bad state:

```bash
terraform plan -replace=docker_container.web
```

```text
  # docker_container.web will be replaced, as requested
  …
Plan: 1 to add, 0 to change, 1 to destroy.
```

## Destroy First, or Create First?

A replacement is two operations, and their order matters. By default, Terraform destroys the old object and then creates the new one, which the plan marks as `-/+`. In between, there is no container at all, as the top of **Figure 2** shows.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-21-terraform-plan/replacement_order.svg" width="760" height="350" class="zoomable" style="display: block; margin: 0 auto" alt="Two timelines. Top, the default order: the old container web on port 8080 is destroyed before the new web on port 8081 is created, leaving a gap with no container. Bottom, create_before_destroy: the new container web-8081 on port 8081 is created while the old web on port 8080 still runs, and the old one is then deposed and destroyed. While both exist, their names and ports must differ.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 2.</strong> The two orders of a replacement</figcaption>
</figure>

The [`create_before_destroy`](https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle) setting reverses the order, and the plan marks it as `+/-`. Let's add it to `web` and apply the move to port 8081:

```hcl
  lifecycle {
    create_before_destroy = true
  }
```

```text
docker_container.web: Creating...

Error: Unable to create container: Error response from daemon: Conflict.
The container name "/web" is already in use by container
"6dcd490caa9d…". You have to remove (or rename) that container to be
able to reuse that name.
```

The old container still holds the name `web`. The documentation warns about exactly this: many kinds of object have unique names, and with `create_before_destroy` the old object and the new one exist at the same time. So the new container needs a name of its own. Let's change `name` to `"web-8081"` and apply again:

```text
docker_container.web: Creating...
docker_container.web: Creation complete after 0s [id=34261087e38a…]
docker_container.web (deposed object 00c92610): Destroying... [id=6dcd…]
docker_container.web: Destruction complete after 0s

Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
```

While the new container is created, Terraform keeps the old one in the state as a **deposed object**: no longer the object behind `docker_container.web`, but not destroyed yet. Once the new one exists, Terraform destroys it, as in the bottom of **Figure 2**. The port had to differ too, and here it did, because moving to 8081 was the point of the change.

Taking `create_before_destroy` out again and going back to `web` on port 8080 shows the default order in the log:

```text
docker_container.web: Destroying... [id=34261087e38a…]
docker_container.web: Destruction complete after 0s
docker_container.web: Creating...
docker_container.web: Creation complete after 0s [id=2637258a6aad…]

Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
```

# Renaming Without Replacing

The state links each real object to an address, so the address is the object's identity. Let's rename the resource block `docker_container.cache` to `docker_container.redis`, and update the reference in `web` to `docker_container.redis.name`. The container's `name` stays `"cache"`, so nothing about the container itself changes. The plan doesn't see it that way:

```text
  # docker_container.cache will be destroyed
  # (because docker_container.cache is not in configuration)
  - resource "docker_container" "cache" {
      …
  # docker_container.redis will be created
  + resource "docker_container" "redis" {
      …
Plan: 1 to add, 0 to change, 1 to destroy.
```

Terraform finds an address in the state that is no longer in the configuration, and an address in the configuration that isn't in the state. Applying this plan can even fail. The two resources don't depend on each other, so Terraform may run both operations at the same time, and in the run for this post it did:

```text
docker_container.cache: Destroying... [id=0fa40967fa93…]
docker_container.redis: Creating...
docker_container.cache: Destruction complete after 0s

Error: Unable to create container: Error response from daemon: Conflict.
The container name "/cache" is already in use by container
"0fa40967fa93…". You have to remove (or rename) that container to be
able to reuse that name.
```

A second apply succeeded, but by then the old container was gone, with any data in it. A [`moved` block](https://developer.hashicorp.com/terraform/language/modules/develop/refactoring), available since Terraform 1.1, tells Terraform that the two addresses belong to the same object:

```hcl
moved {
  from = docker_container.cache
  to   = docker_container.redis
}
```

With it, the plan only moves the address in the state:

```text
  # docker_container.cache has moved to docker_container.redis
    resource "docker_container" "redis" {
        id                                          = "0fa40967fa93…"
        name                                        = "cache"
        # (51 unchanged attributes hidden)

        # (1 unchanged block hidden)
    }

Plan: 0 to add, 0 to change, 0 to destroy.
```

# Drift

Changes made outside Terraform are called **drift**. Let's set a restart policy on `web` by hand:

```bash
docker update --restart=always web
```

A plain `terraform plan` would set it back to `"no"`, the default, since our configuration doesn't mention a restart policy. If the change was intended, we can record it in the state instead. [`terraform apply -refresh-only`](https://developer.hashicorp.com/terraform/cli/commands/plan) updates the state to match the real objects, without changing them:

```text
Note: Objects have changed outside of Terraform

…
  # docker_container.web has changed
  ~ resource "docker_container" "web" {
      …
      ~ restart                                     = "no" -> "always"
      …
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
```

The next plan still wants to undo it:

```text
  # docker_container.web will be updated in-place
  ~ resource "docker_container" "web" {
      …
      ~ restart                                     = "always" -> "no"
      …
Plan: 0 to add, 1 to change, 0 to destroy.
```

The state now agrees with Docker, but the configuration doesn't, and the configuration always wins. To keep the change, it has to go into `main.tf`. With `restart = "always"` in the `web` block, the plan reports `No changes.` So `-refresh-only` is a safe way to look at drift, but only the configuration can make it permanent.

# Saved Plans

Without a plan file, `terraform apply` makes a new plan and asks us to approve it. At a terminal, that's what we want. In a pipeline, the plan reviewed in a pull request and the apply that runs after the merge can be hours apart. A saved plan closes that gap:

```bash
terraform plan -out=tfplan
terraform apply tfplan
```

With a plan file, `apply` doesn't ask for approval, because it performs exactly the saved actions. If the state has changed since the plan was saved, it refuses. Here, someone applied a different restart policy after we had saved ours:

```text
Error: Saved plan is stale

The given plan file can no longer be applied because the state was
changed by another operation after the plan was created.
```

Terraform stores secret values in plan files as well as in the state, so a saved plan needs the same care. The [sensitive data guide](https://developer.hashicorp.com/terraform/language/manage-sensitive-data) explains how to protect both.

# Cleaning Up

`terraform destroy` walks the same graph in reverse: an object is destroyed only after everything that depends on it is gone.

```text
docker_container.web: Destroying... [id=e708f097978f…]
docker_container.web: Destruction complete after 0s
docker_image.nginx: Destroying... [id=sha256:1881968aff6f…]
docker_container.cache: Destroying... [id=4f313da6548a…]
docker_container.cache: Destruction complete after 1s
docker_network.app: Destroying... [id=d2b6d0de818f…]
docker_image.redis: Destroying... [id=sha256:7c001f908c1f…]
docker_image.nginx: Destruction complete after 1s
docker_image.redis: Destruction complete after 0s
docker_network.app: Destruction complete after 2s

Destroy complete! Resources: 5 destroyed.
```

`web` goes first. Then `cache` and the nginx image, which only `web` needed, go at once, and the network and the Redis image follow once `cache` is gone.

# Conclusion

A Terraform plan is the difference between the configuration and the refreshed state, carried out in the order of the dependency graph. The surprises come from what `main.tf` doesn't show: the provider decides what forces a replacement, the address decides which object is which, and the configuration wins over anything changed by hand. With those three rules in mind, a plan is easy to read, and a plan we have read and saved is the safest way to change infrastructure.
