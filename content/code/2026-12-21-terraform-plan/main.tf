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
