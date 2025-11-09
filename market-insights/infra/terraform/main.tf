terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }
  }
}

provider "azurerm" {
  features {}

  client_id       = var.client_id
  client_secret   = var.client_secret
  tenant_id       = var.tenant_id
  subscription_id = var.subscription_id
}



# Get existing Resource Group
data "azurerm_resource_group" "rg" {
  name = var.resource_group_name
}

# Create Storage Account with ADLS Gen2 Enabled
resource "azurerm_storage_account" "storage" {
  name                     = var.storage_account_name
  resource_group_name      = data.azurerm_resource_group.rg.name
  location                 = data.azurerm_resource_group.rg.location
  account_tier             = var.account_tier
  account_replication_type = var.replication_type
  is_hns_enabled           = true

  https_traffic_only_enabled       = true
  min_tls_version                = "TLS1_2"
  allow_nested_items_to_be_public = false
  tags                           = var.tags
}

# Output Storage Account Name
output "storage_account_name" {
  value = azurerm_storage_account.storage.name
}


# Create a dedicated Resource Group for AKS Network Resources
# This is a best practice to keep AKS-related resources organized
resource "azurerm_resource_group" "aks_rg" {
  name     = "${var.resource_group_name}-aks"
  location = data.azurerm_resource_group.rg.location
}

# Create Azure Kubernetes Service (AKS) Cluster
resource "azurerm_kubernetes_cluster" "aks_cluster" {
  name                = var.cluster_name
  location            = data.azurerm_resource_group.rg.location
  resource_group_name = data.azurerm_resource_group.rg.name
  dns_prefix          = var.cluster_name
  kubernetes_version  = var.kubernetes_version

  # Use a System-Assigned Managed Identity for simplicity and security
  identity {
    type = "SystemAssigned"
  }

  default_node_pool {
    name                 = "systempool"
    vm_size              = var.node_vm_size
    node_count           = var.node_count
    os_disk_size_gb      = 50
    vnet_subnet_id       = null # Change "" to null
    tags                 = var.tags
  }

  tags = var.tags
}

# Output the AKS cluster name and ID for easy reference
output "aks_cluster_name" {
  value = azurerm_kubernetes_cluster.aks_cluster.name
}

output "aks_cluster_id" {
  value = azurerm_kubernetes_cluster.aks_cluster.id
}