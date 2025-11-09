
variable "client_id" {
  description = "Azure Service Principal Client ID"
  type        = string
}

variable "client_secret" {
  description = "Azure Service Principal Client Secret"
  type        = string
  sensitive   = true
}

variable "tenant_id" {
  description = "Azure Tenant ID"
  type        = string
}

variable "subscription_id" {
  description = "Azure Subscription ID"
  type        = string
}

# Existing Resource Group Name
variable "resource_group_name" {
  description = "Name of the existing Resource Group"
  type        = string
}

# Location - We will fetch it from the existing RG, so not needed manually
# But if you want to override, you can still define it
variable "location" {
  description = "Azure region for the storage account"
  type        = string
  default     = ""
}

# Storage Account Name
variable "storage_account_name" {
  description = "Name of the Azure Storage Account"
  type        = string
}

# Storage Account Tier
variable "account_tier" {
  description = "Performance tier of the storage account"
  type        = string
  default     = "Standard"
}

# Storage Replication Type
variable "replication_type" {
  description = "Replication type for the storage account"
  type        = string
  default     = "LRS"
}

# Tags
variable "tags" {
  description = "A map of tags to assign to resources"
  type        = map(string)
  default = {
    environment = "demo"
    owner       = "admin"
  }
}


# variables.tf
variable "cluster_name" {
  description = "The name of the AKS cluster."
  type        = string
  default     = "TushBitsCluster"
}

variable "kubernetes_version" {
  description = "The Kubernetes version for the AKS cluster."
  type        = string
  default     = "1.32.3" # or another preferred version
}

variable "node_vm_size" {
  description = "The VM size of the AKS worker nodes."
  type        = string
  default     = "Standard_D2s_v3"
}

variable "node_count" {
  description = "The number of worker nodes in the default node pool."
  type        = number
  default     = 2
}