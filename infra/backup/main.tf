terraform {
  required_version = "= 1.13.2"
  required_providers {
    b2 = {
      source  = "Backblaze/b2"
      version = "0.15.0"
    }
    onepassword = {
      source  = "1Password/onepassword"
      version = "3.5.0"
    }
  }
  backend "local" {
    path = "backup.tfstate"
  }
  encryption {
    key_provider "pbkdf2" "backup" {
      passphrase = var.state_passphrase
    }
    method "aes_gcm" "backup" {
      keys = key_provider.pbkdf2.backup
    }
    state {
      method   = method.aes_gcm.backup
      enforced = true
    }
    plan {
      method   = method.aes_gcm.backup
      enforced = true
    }
  }
}

variable "state_passphrase" {
  type      = string
  sensitive = true
  ephemeral = true
  validation {
    condition     = length(var.state_passphrase) >= 16
    error_message = "Supply the independent backup-state passphrase from 1Password (at least 16 characters), never the Talos passphrase."
  }
}

variable "provision_runtime_credentials" {
  type        = bool
  default     = false
  description = "Enable only after an authorized Windows-local SDK writer and independent recovery are verified."
}

provider "b2" {}

import {
  to = b2_bucket.backup
  id = "8a6f23878ab0beb4a3120e11"
}

resource "b2_bucket" "backup" {
  bucket_name = "homelab-backup-b2"
  bucket_type = "allPrivate"
  default_server_side_encryption {
    algorithm = "AES256"
    mode      = "SSE-B2"
  }
  file_lock_configuration {
    is_file_lock_enabled = false
  }
  lifecycle { prevent_destroy = true }
}

resource "b2_application_key" "runtime" {
  count        = var.provision_runtime_credentials ? 1 : 0
  key_name     = "homelab-backup-b2"
  bucket_ids   = [b2_bucket.backup.bucket_id]
  capabilities = ["listBuckets", "listFiles", "readFiles", "writeFiles", "deleteFiles"]
  lifecycle { prevent_destroy = true }
}
