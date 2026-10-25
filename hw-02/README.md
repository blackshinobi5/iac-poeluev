# Стенд варианта 05 в Terraform (hw-02)

Веб-серверы nginx за сетевым балансировщиком Yandex Cloud. Серверы стоят в двух зонах (ru-central1-d и ru-central1-e), каждый отвечает строкой «vmlab имя-машины» на порту 8015, балансировщик принимает запросы на порту 80.

В стенд входят: сеть, две подсети (10.15.1.0/24 в зоне d и 10.15.2.0/24 в зоне e), веб-серверы (число задаётся count), целевая группа и балансировщик. Файлы: versions.tf, main.tf, outputs.tf, cloud-init.tpl.yaml.

## Что нужно

Terraform 1.5 или новее, настроенный yc, файл ключа сервисного аккаунта. Переменные окружения живут до закрытия терминала, в новом окне их нужно задать заново:

```
export YC_SERVICE_ACCOUNT_KEY_FILE=$HOME/.yc-keys/poeluev-05-key.json
export YC_CLOUD_ID=$(yc config get cloud-id)
export YC_FOLDER_ID=$(yc config get folder-id)
export YC_ZONE=ru-central1-d
```

## Как поднять

```
cd hw-02
terraform init
terraform apply
for i in $(seq 1 40); do curl -s "$(terraform output -raw lb_url)/"; done | sort | uniq -c
```

Через 1–2 минуты после apply должны ответить все машины: nginx ставится при первой загрузке.

## Как снести

```
terraform destroy
yc compute instance list
yc compute disk list
yc vpc address list
yc load-balancer network-load-balancer list
yc vpc network list
```

После destroy списки пусты, в сетях остаётся только default.

## Что менять под свой вариант

- префикс poeluev-05 в именах ресурсов;
- зоны и адреса подсетей;
- число машин: count в ресурсе web;
- порт 8015 в трёх местах: templatefile, target_port слушателя и порт проверки состояния;
- слово vmlab в templatefile;
- открытый ключ SSH в ssh_key (main.tf).

## Если страница не открылась

- Цели UNHEALTHY: порт проверки должен совпадать с портом nginx, в целевую группу должны попадать внутренние адреса (ip_address), а не публичные.
- Отвечает одна машина: подождать 1–2 минуты и повторить выборку из 40 запросов.
- apply отказывает в правах: в этом окне терминала нет переменных YC_*.
- Quota vpc.externalAddresses exceeded: удалить остатки прошлых работ.
- Resource allocation is restricted при создании машины: в этой зоне недоступно создание машин, заменить зону в main.tf.
