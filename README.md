# ЛР5. Инфраструктура как код (Terraform и S3)

Terraform создаёт бакет в объектном хранилище VK Cloud (регион `ru-msk`) и загружает в него два приватных объекта. AWS Provider работает с S3-совместимым API VK Cloud через собственный endpoint.

В `provider.tf` используются AWS Provider версии `6.22.0` и `region = "us-east-1"` для совместимости с S3 API. В этой версии при таком значении региона запрос создания бакета отправляется без XML-блока `CreateBucketConfiguration`. Версия `6.70.0` отправляет этот блок даже без указанного региона размещения, и VK Cloud возвращает `InvalidLocationConstraint`. Фактическое размещение бакета задаётся московским endpoint `https://hb.ru-msk.vkcloud-storage.ru`. При переходе с другой версии провайдера выполни `terraform init -upgrade`.

| Локальный файл | Ключ объекта в S3 |
| --- | --- |
| `docs/readme.md` | `object-one` |
| `docs/video.mp4` | `tmp/object-two` |

Связь объектов с ресурсом бакета задаёт порядок создания. `source_hash` вычисляет MD5 локального файла, поэтому при изменении его содержимого Terraform обновит соответствующий объект.

## 1. Установить Terraform на macOS

При установленном Homebrew выполни команды в терминале.

```bash
brew tap hashicorp/tap
brew install hashicorp/tap/terraform
terraform version
```

[Официальная инструкция по установке](https://developer.hashicorp.com/terraform/install)

## 2. Получить ключи доступа в VK Cloud

В личном кабинете VK Cloud открой объектное хранилище (S3) и создай S3-аккаунт с доступом на создание бакетов и загрузку объектов. Сохрани Access Key ID и Secret Access Key. Бакет создаст Terraform.

Перейди в каталог лабораторной работы.

```bash
cd ~/Projects/11Semestr/Cloud/lab5
```

В свежем клоне создай локальный файл переменных из шаблона.

```bash
cp -n terraform.tfvars.example terraform.tfvars
chmod 600 terraform.tfvars
```

Открой `terraform.tfvars` в редакторе и подставь значения ключей.

```hcl
access_key  = "INSERT_ACCESS_KEY"
secret_key  = "INSERT_SECRET_KEY"
bucket_name = "lab5-s3-change-me"
```

Для `bucket_name` укажи уникальное имя. В подготовленной локальной копии уже задано случайное имя. При конфликте выбери другое имя из строчных латинских букв, цифр и дефисов.

Файл `terraform.tfvars`, состояние Terraform и скачанный провайдер исключены из Git через `.gitignore`. В репозиторий можно добавить `.terraform.lock.hcl`, который появится после инициализации.

## 3. Настроить зеркало провайдеров

Для скачивания AWS Provider используется зеркало VK Cloud. В каталоге лабораторной уже лежит шаблон `.terraformrc.example`.

```bash
cp -n .terraformrc.example ~/.terraformrc
```

Если `~/.terraformrc` уже существует, можно использовать подготовленную конфигурацию только для этой лабораторной, задав в текущем терминале следующую переменную.

```bash
export TF_CLI_CONFIG_FILE="$PWD/.terraformrc.example"
```

[Конфигурация Terraform CLI](https://developer.hashicorp.com/terraform/cli/config/config-file)

## 4. Создать инфраструктуру

Выполни команды по порядку из каталога `lab5`.

```bash
terraform init
terraform fmt -check
terraform validate
terraform plan
terraform apply
```

Ожидаемый результат первого плана — `3 to add, 0 to change, 0 to destroy` (один бакет и два объекта). При применении проверь план и введи `yes`. После успешного создания Terraform выведет имя бакета и два ключа объектов.

## 5. Проверить результат

```bash
terraform output
terraform state list
terraform plan
```

В состоянии должно быть три ресурса, а повторный план без изменения файлов должен показывать `No changes`.

В VK Cloud открой объектное хранилище, найди бакет по имени из `terraform output` и проверь наличие `object-one` и `tmp/object-two`. При необходимости скачай объекты и сравни их с файлами из `docs/`. Сделай скриншот бакета с объектами для демонстрации преподавателю.

## 6. Удаление ресурсов после сдачи

Когда бакет больше не нужен, выполни `terraform destroy`. Подтверждение `yes` удалит созданные объекты и бакет. Параметр `force_destroy = true` также позволяет удалить остальные файлы в этом бакете.

## Документация

- [VK Cloud — использование AWS Provider](https://cloud.vk.ru/docs/ru/tools-for-using-services/terraform/how-to-guides/aws)
- [Terraform — aws_s3_bucket](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/s3_bucket)
- [Terraform — aws_s3_object](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/s3_object)
