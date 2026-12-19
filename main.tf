# Создание бакета в объектном хранилище VK Cloud.
resource "aws_s3_bucket" "example" {
  bucket        = var.bucket_name
  force_destroy = true
}

# Загрузка текстового файла в корень бакета.
resource "aws_s3_object" "object_one" {
  bucket       = aws_s3_bucket.example.id
  key          = "object-one"
  source       = "${path.module}/docs/readme.md"
  acl          = "private"
  content_type = "text/markdown"
  source_hash  = filemd5("${path.module}/docs/readme.md")
}

# Загрузка видео под ключом с префиксом tmp/.
resource "aws_s3_object" "object_two" {
  bucket       = aws_s3_bucket.example.id
  key          = "tmp/object-two"
  source       = "${path.module}/docs/video.mp4"
  acl          = "private"
  content_type = "video/mp4"
  source_hash  = filemd5("${path.module}/docs/video.mp4")
}
