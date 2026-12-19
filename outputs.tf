output "bucket_name" {
  description = "Имя созданного бакета"
  value       = aws_s3_bucket.example.id
}

output "object_keys" {
  description = "Ключи загруженных объектов"
  value = [
    aws_s3_object.object_one.key,
    aws_s3_object.object_two.key,
  ]
}
