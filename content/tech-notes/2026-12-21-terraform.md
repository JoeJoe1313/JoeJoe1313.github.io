---
Title: Terraform
Date: 2026-12-21 07:00
Category: Computer Science
Tags: cs, terraform, docker, tech-notes
Slug: terraform
Status: published
---

**Terraform is a tool that makes your infrastructure match a description you write in files.** You declare the containers, networks, databases, or DNS records you want, and Terraform works out what to create, change, or delete to get there. See the [Terraform documentation](https://developer.hashicorp.com/terraform/intro). The commands here were run with Terraform 1.17.3 and version 4.7.0 of the Docker provider.

## What problem does it solve?

You want an nginx container called `web`, serving on port 8080. With Docker alone, you run a command:

```bash
docker run -d --name web -p 8080:80 nginx:1.29
```

That command is a step, not a result. Run it a second time and it fails, because `web` already exists:

```text
docker: Error response from daemon: Conflict. The container name "/web"
is already in use by container "afd79f66ca4f…". You have to remove (or
rename) that container to be able to reuse that name.
```

To move `web` to port 8081, you have to remember to remove it and run it again. With one container, that's fine. With dozens of cloud resources, three environments, and a team, nobody knows exactly what exists, and a script of steps can't tell which steps still need doing.

Terraform turns this around. You describe the result. Terraform compares it with what exists and does only the difference. If nothing differs, it does nothing.

## How do I use it?

Describe `web` in a file called `main.tf`, written in HCL, HashiCorp's configuration language:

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

resource "docker_image" "nginx" {
  name = "nginx:1.29"
}

resource "docker_container" "web" {
  name  = "web"
  image = docker_image.nginx.image_id

  ports {
    internal = 80
    external = 8080
  }
}
```

A *provider* is a plugin that knows one API, here [Docker's](https://registry.terraform.io/providers/kreuzwerker/docker/latest/docs). Each `resource` block declares one object, and its *address*, such as `docker_container.web`, is how Terraform refers to it. The container refers to `docker_image.nginx.image_id`, so Terraform pulls the image first.

In the same folder, download the provider:

```bash
terraform init
```

This also writes `.terraform.lock.hcl`, which records the exact provider version. Commit it, so everyone gets the same one. Then ask Terraform what it would do:

```bash
terraform plan
```

The plan lists every change. Shortened:

```text
  # docker_container.web will be created
  + resource "docker_container" "web" {
      + name                                        = "web"
      …
      + ports {
          + external = 8080
          + internal = 80
          + ip       = "0.0.0.0"
          + protocol = "tcp"
        }
    }

  # docker_image.nginx will be created
  + resource "docker_image" "nginx" {
      + id          = (known after apply)
      + image_id    = (known after apply)
      + name        = "nginx:1.29"
      + repo_digest = (known after apply)
    }

Plan: 2 to add, 0 to change, 0 to destroy.
```

`+` means create, `~` update, and `-` destroy. `(known after apply)` marks values that only exist once the object does, such as the image ID. To make the changes, run `terraform apply`. It shows the same plan and waits for you to type `yes`:

```text
docker_image.nginx: Creating...
docker_image.nginx: Creation complete after 8s [id=sha256:1881968aff6f…]
docker_container.web: Creating...
docker_container.web: Creation complete after 0s [id=afd79f66ca4f…]

Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

`curl localhost:8080` now returns the nginx welcome page. Run `terraform apply` again, and nothing happens:

```text
No changes. Your infrastructure matches the configuration.
```

Now change `external = 8080` to `8081` and plan again. Docker can't change the ports of an existing container, so Terraform plans to replace it:

```text
  # docker_container.web must be replaced
-/+ resource "docker_container" "web" {
        name                                        = "web"
        …
      ~ ports {
          ~ external = 8080 -> 8081 # forces replacement
            # (3 unchanged attributes hidden)
        }
    }

Plan: 1 to add, 0 to change, 1 to destroy.
```

When you're done, `terraform destroy` deletes everything Terraform created here, the container first and then the image. HashiCorp's [Docker tutorial](https://developer.hashicorp.com/terraform/tutorials/docker-get-started) walks through a similar example.

## How does Terraform know what exists?

After the first apply, Terraform writes a *state file*, `terraform.tfstate`, next to `main.tf`. It is JSON that links each address to the real object, here `docker_container.web` to container `afd79f66ca4f`, with every attribute Terraform last saw. `terraform state list` shows the addresses:

```text
docker_container.web
docker_image.nginx
```

Before every plan, Terraform *refreshes*: it asks the provider for the current attributes of each object in the state. Then it compares the configuration with the refreshed state (**Figure 1**). The [state documentation](https://developer.hashicorp.com/terraform/language/state) has the details.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-21-terraform/plan_inputs.svg" width="760" height="370" class="zoomable" style="display: block; margin: 0 auto" alt="Three sources feed a plan. main.tf holds what you want. terraform.tfstate holds what Terraform last saw, linking docker_container.web to container afd79f66ca4f. Docker holds what really exists. Step 1, refresh, reads Docker into the state. Step 2, terraform plan, compares main.tf with the refreshed state. Step 3, apply, makes the changes in Docker. terraform plan runs steps 1 and 2, and terraform apply runs all three.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Only the state links the name <code>docker_container.web</code> to container <code>afd79f66ca4f</code>. Without it, Terraform couldn't tell its own objects from anyone else's.</figcaption>
</figure>

The refresh is how Terraform notices *drift*, changes made outside it. Delete the container by hand with `docker rm -f web`, and the next plan creates it again:

```text
  # docker_container.web will be created
  + resource "docker_container" "web" {
  …
Plan: 1 to add, 0 to change, 0 to destroy.
```

Change it by hand with `docker update --restart=always web`, and the next plan sets it back:

```text
  # docker_container.web will be updated in-place
  ~ resource "docker_container" "web" {
      …
      ~ restart                                     = "always" -> "no"
```

[How Terraform Plans Changes]({filename}/articles/2026-12-21-terraform-plan.md) follows a plan step by step on a larger example, with the dependency graph, replacements, and renames.

## What should I watch out for?

- **The state file can contain secrets in plain text.** A password you pass to a resource ends up in the state, and in saved plans too. Don't commit `terraform.tfstate`. For shared work, keep it in a [remote backend](https://developer.hashicorp.com/terraform/language/backend), such as an S3 bucket or Azure Storage, encrypted and with limited access. Terraform 1.10 and later can keep [ephemeral values](https://developer.hashicorp.com/terraform/language/manage-sensitive-data) out of the state entirely.
- **Two people applying at once can overwrite each other's changes.** Use a backend that supports [state locking](https://developer.hashicorp.com/terraform/language/state/locking). Terraform then locks the state during every operation that could write it. Not every backend supports locking.
- **Look for "forces replacement" in every plan.** Replacing a database deletes its data. For objects that must survive, add `lifecycle { prevent_destroy = true }`, and Terraform rejects any plan that would destroy them. This doesn't protect an object whose resource block you delete. See the [lifecycle documentation](https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle).
- **`terraform apply` makes a new plan.** If something changed since you reviewed the plan, you approve a different one. Save the plan you reviewed with `terraform plan -out=tfplan`, and apply exactly that with `terraform apply tfplan`. If the state has changed in between, Terraform refuses the saved plan as stale. See the [apply documentation](https://developer.hashicorp.com/terraform/cli/commands/apply).
- **Terraform ignores objects it didn't create.** A container you started by hand isn't in the state, so Terraform won't change or delete it. If your configuration declares one with the same name, `apply` fails with a name conflict. Bring existing objects under Terraform with an [`import` block](https://developer.hashicorp.com/terraform/language/import).
- **Renaming a resource block replaces the object.** Terraform matches configuration to state by address, so renaming `docker_container.web` to `docker_container.frontend` plans a destroy and a create. Add a [`moved` block](https://developer.hashicorp.com/terraform/language/modules/develop/refactoring) to say it's the same object.

## When is it worth it?

- **Many resources that depend on each other**, such as networks, databases, and services in a cloud account.
- **Several copies of one setup**, such as development, staging, and production.
- **A team.** Reviewers read the plan the way they read a code diff, before anything changes.
- **Rebuilding.** The configuration records everything that exists, so you can recreate it after a mistake or in a new account.

For containers on your laptop, Docker Compose is simpler. Use Terraform when infrastructure outlives your terminal session and more than one person changes it. Start with one resource you already have: write its block, import it, and let `terraform plan` tell you whenever reality drifts.
