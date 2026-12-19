# ЛР4. Развёртывание Flask в Kubernetes на VK Cloud

Приложение ЛР3 запускается в одноузловом кластере K3s на виртуальной машине VK Cloud. Браузер открывает сайт через SSH-туннель, а Flask обращается к VK Cloud Vision. В репозитории есть исходники Flask, Dockerfile и манифесты Kubernetes.

## 1. Подготовить ВМ и пройти интерактивный урок

Для работы использовалась одна ВМ VK Cloud с Ubuntu 24.04, 1 vCPU, 2 ГБ RAM, SSD на 20 ГБ и внешним IPv4. Для повторного развёртывания лучше выбрать 2 vCPU и 4 ГБ RAM. ВМ нужен исходящий интернет-доступ. Для подключения выбери свой SSH-ключ и разреши входящий TCP 22 с IP своего компьютера. Команды для облака ниже используют SSH и установленный на ВМ клиент `k3s kubectl`. [Требования K3s](https://docs.k3s.io/installation/requirements) · [Подключение по SSH в VK Cloud](https://raw.githubusercontent.com/vk-cs/docs-public/master/docs/ru/computing/iaas/instructions/vm/vm-connect/vm-connect-nix/vm-connect-nix.md)

Для пункта задания об интерактивном туториале создай учебный Deployment, посмотри его Pod и измени число реплик в браузерной песочнице. [Песочница Kubernetes](https://killercoda.com/kubernetes)

## 2. Установить K3s

В терминале Mac открой папку `lab4` и задай адрес SSH и путь к приватной части своего ключа. Укажи фактическое имя ключа и внешний IP ВМ.

```bash
VM='ubuntu@ВНЕШНИЙ_IP'
KEY="$HOME/.ssh/id_ed25519"

ssh -i "$KEY" -o IdentitiesOnly=yes "$VM"
```

Команды ниже выполняются внутри Ubuntu. Веб-приложение будет доступно через SSH, поэтому установка выполняется без Traefik и ServiceLB. Для проверки готовности Pod и ручного масштабирования также достаточно кластера без Metrics Server. [Установка K3s](https://docs.k3s.io/quick-start) · [Сетевые компоненты K3s](https://docs.k3s.io/networking/networking-services)

```bash
curl -fsSL https://get.k3s.io -o /tmp/install-k3s.sh
sudo env INSTALL_K3S_CHANNEL=v1.35 sh /tmp/install-k3s.sh server \
  --disable=traefik --disable=servicelb --disable=metrics-server
sudo k3s kubectl get nodes -L kubernetes.io/arch
```

Дождись статуса `Ready`. Для следующих команд выйди из Ubuntu через `exit`.

## 3. Собрать образ и импортировать на ВМ

На Mac в папке `lab4` собери образ для архитектуры узла. Для Intel или AMD используй `linux/amd64`, для ARM — `linux/arm64`. Тег образа совпадает с тегом в `k8s/deployment.yaml`.

```bash
docker buildx build --platform linux/amd64 --load -t lab4-vision:1.0 .
set -o pipefail
docker save lab4-vision:1.0 | gzip -c |
  ssh -i "$KEY" -o IdentitiesOnly=yes "$VM" 'gzip -dc | sudo k3s ctr images import -'
```

Образ попадает во встроенный в K3s containerd. При запуске Pod Kubernetes использует образ на узле благодаря политике `IfNotPresent`. [Импорт образов в K3s](https://docs.k3s.io/add-ons/import-images)

## 4. Развернуть приложение

Выполняй из `lab4` на Mac. Если ЛР3 лежит рядом, используй её `.env`. В отдельном клоне можно сделать собственный `.env` по образцу `.env.example` и заменить путь в команде. Данные уходят по SSH и сохраняются в Kubernetes Secret.

```bash
ssh -i "$KEY" -o IdentitiesOnly=yes "$VM" \
  'sudo k3s kubectl apply -f -' < k8s/namespace.yaml

ssh -i "$KEY" -o IdentitiesOnly=yes "$VM" \
  'sudo k3s kubectl -n lab4 create secret generic vision-settings --from-env-file=/dev/stdin --dry-run=client -o yaml | sudo k3s kubectl -n lab4 apply --server-side -f -' \
  < ../lab3/.env

cat k8s/deployment.yaml <(printf '\n---\n') k8s/service.yaml |
  ssh -i "$KEY" -o IdentitiesOnly=yes "$VM" 'sudo k3s kubectl -n lab4 apply -f -'

ssh -i "$KEY" -o IdentitiesOnly=yes "$VM" \
  'sudo k3s kubectl -n lab4 rollout status deployment/lab4-vision --timeout=180s &&
   sudo k3s kubectl -n lab4 get deployment,pods,services -o wide'
```

Если Pod не готов, подключись по SSH и выполни `sudo k3s kubectl -n lab4 describe pod ИМЯ_POD`. Если обновил Secret, перезапусти приложение через `sudo k3s kubectl -n lab4 rollout restart deployment/lab4-vision`.

## 5. Открыть сайт и показать работу

На Mac запусти туннель и оставь терминал открытым:

```bash
ssh -i "$KEY" -o IdentitiesOnly=yes -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:8084:127.0.0.1:8084 "$VM" \
  'sudo k3s kubectl -n lab4 port-forward service/lab4-vision 8084:80'
```

Открой http://127.0.0.1:8084 и загрузи фото. Порт 8083 используется локальной ЛР3, порт 8084 ведёт через SSH к приложению на ВМ. Проверка `curl -fsS http://127.0.0.1:8084/healthz` подтверждает только доступность сайта. Результат загрузки фото подтверждает работу Vision из облака. [kubectl port-forward](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_port-forward/)

На защите покажи ВМ в VK Cloud, затем на ВМ выполни:

```bash
sudo k3s kubectl get nodes -o wide
sudo k3s kubectl -n lab4 get deployment,pods,services
sudo k3s kubectl -n lab4 scale deployment/lab4-vision --replicas=2
sudo k3s kubectl -n lab4 rollout status deployment/lab4-vision
sudo k3s kubectl -n lab4 get deployment,pods -o wide
sudo k3s kubectl -n lab4 scale deployment/lab4-vision --replicas=1
```

На двух репликах вывод должен показывать `2/2` и два готовых Pod. Один рабочий узел может запускать несколько Pod, если хватает ресурсов.

### Что сказать преподавателю

> Я развернул сайт из ЛР3 в K3s на виртуальной машине VK Cloud. Образ собрал на Mac для архитектуры узла и импортировал в containerd. Deployment поддерживает заданное число Pod, Service направляет запросы к приложению, а Secret передаёт серверу токен Vision. Я проверил распознавание фотографии из облака и могу показать масштабирование через kubectl.

| Команда | Назначение |
| --- | --- |
| `get nodes` | Показывает узлы кластера и их готовность |
| `apply -f` | Создаёт или обновляет ресурс по манифесту |
| `rollout status` | Ждёт готовности Deployment |
| `get deployment,pods,services` | Показывает состояние приложения |
| `describe pod` | Показывает сведения о Pod и события запуска |
| `port-forward` | Пробрасывает порт сервиса для демонстрации сайта |
| `scale --replicas=2` | Увеличивает число экземпляров приложения |

### Что отправить

Ссылку на отдельный Git-репозиторий ЛР4 с исходниками, Dockerfile, YAML и этим README. Для приватного репозитория выдай преподавателю доступ. Подготовь скриншот результата распознавания и вывод команд `get nodes` и `get deployment,pods,services`. Токен, `.env`, SSH-ключи и файлы доступа к кластеру хранятся вне Git.
