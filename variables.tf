variable "access_key" {
  description = "Access Key для S3 в VK Cloud"
  type        = string
  sensitive   = true
}

variable "secret_key" {
  description = "Secret Key для S3 в VK Cloud"
  type        = string
  sensitive   = true
}

variable "bucket_name" {
  description = "Уникальное имя S3-бакета"
  type        = string
}
