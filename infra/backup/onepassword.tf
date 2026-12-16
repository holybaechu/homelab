variable "onepassword_vault_id" {
  type        = string
  default     = ""
  description = "Privately verified Homelab vault UUID; only use an explicitly authorized local provisioning writer."
  validation {
    condition     = !var.provision_runtime_credentials || can(regex("^[a-z0-9]{26}$", var.onepassword_vault_id))
    error_message = "Credential provisioning requires the verified Homelab vault UUID and an approved writer."
  }
}

provider "onepassword" {}

resource "onepassword_item" "runtime" {
  for_each = var.provision_runtime_credentials ? toset(["b2"]) : toset([])
  vault    = var.onepassword_vault_id
  title    = "homelab-backup-b2"
  category = "password"
  section {
    label = "credentials"
    field {
      label = "access-key-id"
      type  = "CONCEALED"
      value = b2_application_key.runtime[0].application_key_id
    }
    field {
      label = "secret-access-key"
      type  = "CONCEALED"
      value = b2_application_key.runtime[0].application_key
    }
    field {
      label = "restic-password"
      type  = "CONCEALED"
      password_recipe {
        length  = 64
        digits  = true
        symbols = false
      }
    }
  }
  lifecycle { prevent_destroy = true }
}
