# Cisco Packet Tracer — задание 1

Практическая работа «Подключение проводной и беспроводной локальных сетей».

## Файлы решения

- [Файл задания с восемью добавленными соединениями (.pka)](packet-tracer/Задание_1_соединения.pka)
- [Та же рабочая топология без оболочки задания (.pkt)](packet-tracer/Задание_1_топология.pkt)
- [Ответы и команды проверки — PDF](packet-tracer/Задание_1_ответы.pdf)
- [Ответы — Word](packet-tracer/Задание_1_ответы.docx)
- [Ответы — текст](packet-tracer/Задание_1_ответы.txt)
- [Комплект решения — ZIP](packet-tracer/Задание_1_решение.zip)
- [Исходное задание](packet-tracer/original/Задание%201%20(1).pka)

В каталоге `packet-tracer` также сохранены извлечённые инструкции, исходный и
изменённый XML, скрипты подготовки файлов и результаты структурной проверки.

## Что выполнено

Добавлены восемь соединений с указанными в задании портами и подходящими типами
кабелей. Для Router1 — Switch используется оптоволокно Fiber. Настройки устройств,
исходная топология и критерии оценки задания сохранены. Доменное имя сервера
в этом файле — `netacad.pka`.

Проверены структура, отсутствие повторного использования портов, соответствие
соединений заданию и точное повторное декодирование созданных `.pka` и `.pkt`.
Результаты проверки находятся в [validation.json](packet-tracer/validation.json).

Packet Tracer в среде подготовки отсутствовал. Открытие файлов в программе,
ping, HTTP, доступ через консоль и итоговый балл пока не проверены.

## Проверка в Packet Tracer

1. Открыть `Задание_1_соединения.pka`, выбрать Realtime и подождать около 30 секунд
   либо воспользоваться Fast Forward Time.
2. На Family PC выполнить `ping 10.0.0.254`, затем `ping netacad.pka` и открыть
   `http://netacad.pka` во встроенном браузере.
3. На Home PC выполнить `ping 172.16.0.2`.
4. На Configuration Terminal открыть Terminal с параметрами по умолчанию,
   нажать Enter и выполнить `show ip interface brief` на Router0.
5. Нажать **Check Results**, проверить Assessment Items и сохранить файл.

Ответы к части 5 и порядок действий при ошибке открытия приведены в PDF и Word.

## Скрипты подготовки

Скрипты используют Python 3. Для воспроизведения подготовки в Linux:

```bash
python3 -m venv /tmp/packet-tracer-venv
/tmp/packet-tracer-venv/bin/python -m pip install -r packet-tracer/requirements.txt
git clone https://github.com/strykey/pka-decipher.git /tmp/pka-decipher
git -C /tmp/pka-decipher checkout --detach e7e9dee871eb745d9d762fc76e4ab9c36f54c30e
/tmp/packet-tracer-venv/bin/python packet-tracer/build_solution.py
/tmp/packet-tracer-venv/bin/python packet-tracer/create_report.py
```

`build_solution.py` использует только криптографические модули из внешнего
проекта; они не включены в этот репозиторий. Скрипт меняет блок кабелей рабочей
сети. `create_report.py` создаёт PDF, Word, TXT и ZIP. Для PDF нужны шрифты
`DejaVuSans.ttf` и `DejaVuSans-Bold.ttf` в `/usr/share/fonts/truetype/dejavu`.
