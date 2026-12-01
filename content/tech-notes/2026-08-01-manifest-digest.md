---
Title: Manifest Digest
Date: 2026-08-01 07:00
Modified: 2026-12-01 17:20
Category: Computer Science
Tags: cs, docker, containers, oci, tech-notes
Slug: manifest-digest
Status: published
---

**A manifest digest identifies one exact container image by its content.** A *manifest* is the JSON document that lists an image's configuration and filesystem layers. Its digest is a hash of that document's bytes, usually written as `sha256:` followed by 64 hexadecimal characters. See the [OCI descriptor specification](https://github.com/opencontainers/image-spec/blob/main/descriptor.md).

## How is a digest different from a tag?

A tag such as `nginx:latest` is a name that the registry can move. Pull it again tomorrow and you may get a different image.

A digest reference such as `nginx@sha256:6a3d…` names the content itself. Changing a single byte of the manifest changes its digest, so the same reference always means the same image.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-08-01-manifest-digest/image_digests.svg" width="760" height="376" class="zoomable" style="display: block; margin: 0 auto" alt="A tag and a digest both lead to the nginx image index. The index lists a manifest digest for each platform, and the manifest lists the digests of its configuration and layers. After a new release the tag leads to a newer index, while the digest still leads to the old one.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> Digests link each document to the next, from the index down to the layers. The values are shortened from <code>nginx:latest</code> on 1 December 2026.</figcaption>
</figure>

| | Tag | Digest |
| --- | --- | --- |
| Names | Whatever the registry points it at | Exact bytes |
| Same image next time? | Not guaranteed | Yes |
| How you get updates | Pull again after the tag moves | Change the digest you reference |

## What does the digest cover?

The manifest contains the digest of the configuration and of every layer. Changing any of them changes the manifest, and therefore the manifest's digest. A client can check the size and recompute the digest of what it downloads, and refuse content that doesn't match.

You can do the same check yourself. `--raw` prints the document exactly as the registry stores it:

```bash
docker buildx imagetools inspect --raw nginx:latest | shasum -a 256
```

The result matches the `Digest:` line that `docker buildx imagetools inspect nginx:latest` prints. On 1 December 2026 both gave `6a3df739b631…`. The value changes whenever the tag moves.

## Which digest should I pin?

`nginx:latest` supports several platforms, so the tag leads to an **image index**. The index lists a separate manifest for `linux/amd64`, `linux/arm64`, and so on. The index and the manifests are different documents, so their digests differ.

- **Pin the index digest** when different machines should each get the manifest for their own platform.
- **Pin a manifest digest** when you want one platform only.

```dockerfile
FROM nginx@sha256:6a3df739b6312289e87d70947d900669c1b3087474ece5814b9c01bbf2e6dde3
```

You can also write `nginx:latest@sha256:…`. The tag then helps readers, and the digest decides which image is pulled.

## What should I watch out for?

- **Pinning stops updates, including security fixes.** Nothing changes until you edit the digest. Plan how you will update it, for example with a bot such as Renovate or Dependabot. [Pulling by digest](https://docs.docker.com/reference/cli/docker/image/pull/)
- **A pinned base image doesn't make a build reproducible.** A step such as `RUN apt-get update` still downloads whatever is current when it runs.
- **Not every entry in an index is an image.** In `nginx:latest`, the `unknown/unknown` entries are attestations, such as a list of the software in the image (SBOM) and how it was built.

## When is it worth it?

Use digests in deployments and CI, where every environment should run the same image. A tag is enough while you're trying something locally. Docker's [image digest documentation](https://docs.docker.com/dhi/explore/security-concepts/digests/) has more on pinning.
