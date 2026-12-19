terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source = "hashicorp/aws"
      # В более новых версиях передаётся лишний XML-блок при создании бакета.
      version = "6.22.0"
    }
  }
}

provider "aws" {
  # Для S3-совместимого API отключаем передачу LocationConstraint при создании бакета.
  # Фактический регион VK Cloud определяется адресом endpoint ниже.
  region     = "us-east-1"
  access_key = var.access_key
  secret_key = var.secret_key

  skip_credentials_validation = true
  skip_metadata_api_check     = true
  skip_requesting_account_id  = true
  skip_region_validation      = true
  s3_use_path_style           = true

  endpoints {
    s3 = "https://hb.ru-msk.vkcloud-storage.ru"
  }
}
