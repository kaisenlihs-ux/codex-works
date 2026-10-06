from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from xml.sax.saxutils import escape
import zipfile

ROOT = Path(__file__).resolve().parent
title = 'Задание 1. Подключение проводной и беспроводной локальных сетей'
connections = [
    ('Router0 — Cloud', 'FastEthernet0/0 — Ethernet6', 'Copper Straight-Through'),
    ('Cloud — Cable Modem', 'Coaxial7 — Port 0', 'Coaxial'),
    ('Router0 — Router1', 'Serial0/0/0 — Serial0/0', 'Serial DCE; DCE на Router0'),
    ('Router0 — netacad.pka', 'FastEthernet0/1 — FastEthernet0', 'Copper Cross-Over'),
    ('Configuration Terminal — Router0', 'RS 232 — Console', 'Console / Rollover'),
    ('Router1 — Switch', 'FastEthernet1/0 — FastEthernet0/1', 'Fiber'),
    ('Cable Modem — Wireless Router', 'Port 1 — Internet', 'Copper Straight-Through'),
    ('Wireless Router — Family PC', 'Ethernet 1 — FastEthernet0', 'Copper Straight-Through'),
]
addresses = [
    ('Router0', 'FastEthernet0/0', '192.168.2.1 /24'),
    ('Router0', 'FastEthernet0/1', '10.0.0.1 /24'),
    ('Router0', 'Serial0/0/0', '172.31.0.1 /24'),
    ('Router1', 'Serial0/0', '172.31.0.2 /24'),
    ('Router1', 'FastEthernet1/0', '172.16.0.1 /24'),
    ('Switch', 'Vlan1 (управление)', '172.16.0.2 /24'),
    ('Wireless Router', 'Internet / LAN', '192.168.2.2 /24; 192.168.1.1 /24'),
    ('Family PC', 'FastEthernet0', '192.168.1.102 /24'),
    ('netacad.pka', 'FastEthernet0', '10.0.0.254 /24'),
    ('Home PC', 'Wireless0', 'DHCP, сеть 192.168.1.0 /24'),
]
answers = [
    ('Часть 5, шаг 1в. Сколько проводов подключено к устройству в синей стойке Cloud?',
     'Два: медный прямой кабель к Router0 и коаксиальный кабель к Cable Modem.'),
    ('Часть 5, шаг 2а. Что находится на столе справа от синей стойки Primary Network?',
     'Компьютер Configuration Terminal. Он соединён консольным кабелем с Router0 и используется для настройки маршрутизатора.'),
    ('Часть 5, шаг 3а. Почему к каждому устройству Secondary Network идут два оранжевых кабеля?',
     'Между Router1 и Switch используется дуплексное оптоволоконное соединение. Одна жила передаёт данные, другая принимает; передатчик одного устройства соединён с приёмником другого.'),
    ('Часть 5, шаг 4а. Почему домашняя сеть накрыта овальной сеткой?',
     'Овальная сетка показывает зону покрытия беспроводной сети Wireless Router. Home PC и Home Printer подключаются по Wi-Fi.'),
    ('Часть 5, шаг 4б. Почему в Home Network нет стойки?',
     'В домашней сети используются настольные устройства для дома и небольшого офиса: беспроводной маршрутизатор, кабельный модем, компьютеры и принтер. Стойка для их размещения не требуется.'),
]
intro = ('Решение подготовлено из исходного файла «Задание 1 (1).pka». '
         'В рабочей топологии добавлены восемь кабельных соединений. '
         'Исходные настройки устройств, Wi-Fi, DHCP, DNS и маршрутизации сохранены. '
         'В этом файле сервер и доменное имя называются netacad.pka.')
validation = ('Выполнены проверки структуры файла, всех восьми соединений и повторного '
              'декодирования созданных файлов. Packet Tracer в среде выполнения не установлен: '
              'открытие файлов в программе, ping, HTTP, консольный доступ и итоговый балл '
              'здесь не проверены. Приведённые ниже результаты — ожидаемые после запуска.')
steps = [
    'Открыть «Задание_1_соединения.pka» в Cisco Packet Tracer и выбрать Realtime. '
    'Подождать около 30 секунд либо воспользоваться Fast Forward Time: должны завершиться '
    'получение DHCP-адресов, STP и обмен маршрутами EIGRP.',
    'Family PC → Desktop → Command Prompt: выполнить ping 10.0.0.254, затем ping netacad.pka. '
    'Ожидаются ответы сервера. Первую попытку можно повторить после заполнения ARP-таблиц.',
    'Family PC → Desktop → Web Browser: открыть http://netacad.pka. '
    'Ожидается страница сервера. Для отдельной проверки HTTP можно использовать http://10.0.0.254.',
    'Home PC → Desktop → Command Prompt: выполнить ipconfig, затем ping 172.16.0.2. '
    'Ожидаются адрес из домашней сети 192.168.1.0/24 и ответы Switch.',
    'Configuration Terminal → Desktop → Terminal: принять настройки 9600 бит/с, '
    '8 бит данных, без чётности, 1 стоп-бит, без управления потоком. Нажать Enter '
    'и выполнить show ip interface brief на Router0.',
    'Нажать Check Results → Assessment Items и проверить результат в самом Packet Tracer. '
    'Сохранить файл после запуска и проверок; ответы на часть 5 приведены ниже.',
]
expected = [
    ('FastEthernet0/0', '192.168.2.1', 'up / up'),
    ('FastEthernet0/1', '10.0.0.1', 'up / up'),
    ('Serial0/0/0', '172.31.0.1', 'up / up'),
]
fallback = ('Если файл .pka не открывается, попробовать «Задание_1_топология.pkt»: '
            'он содержит ту же рабочую сеть без оболочки задания. Если версия программы '
            'не принимает оба файла, открыть исходный .pka и выполнить восемь соединений '
            'по таблице. Между Router1 и Switch нужен именно Fiber: оба порта оптические. '
            'Консольное соединение не передаёт IP-трафик; чёрные индикаторы на нём нормальны.')

doc = Document()
sec = doc.sections[0]
sec.top_margin = sec.bottom_margin = Inches(.6)
sec.left_margin = sec.right_margin = Inches(.6)
normal = doc.styles['Normal']
normal.font.name = 'Calibri'; normal.font.size = Pt(10)
normal.paragraph_format.space_after = Pt(5)
doc.add_heading(title, 0)
doc.add_paragraph(intro)
doc.add_heading('Соединения: части 1–3', 1)

def doc_table(headers, rows):
    t = doc.add_table(rows=1, cols=len(headers));t.style = 'Light Shading Accent 1'
    for c, text in zip(t.rows[0].cells, headers): c.text = text
    for row in rows:
        for c, text in zip(t.add_row().cells, row):c.text = text
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                for run in p.runs:run.font.size = Pt(9)
    return t

doc_table(['Устройства', 'Порты', 'Кабель'], connections)
doc.add_heading('Адресация из исходного файла', 1)
doc_table(['Устройство', 'Интерфейс', 'IP-адрес'], addresses)
doc.add_page_break()
doc.add_heading('Часть 4. Проверка подключений', 1)
doc.add_paragraph(validation)
for s in steps: doc.add_paragraph(s, style='List Number')
doc.add_paragraph('Ожидаемые используемые интерфейсы Router0 после установления связи:')
doc_table(['Интерфейс', 'IP-адрес', 'Status / Protocol'], expected)
doc.add_paragraph('Serial0/0/1 и Vlan1 не используются; их состояние down не означает ошибку решения.')
doc.add_heading('Если возникла проблема с открытием', 1)
doc.add_paragraph(fallback)
doc.add_page_break()
doc.add_heading('Часть 5. Ответы по физической топологии', 1)
for q,a in answers:
    doc.add_paragraph(q, style='Heading 2');doc.add_paragraph(a)
doc.save(ROOT / 'Задание_1_ответы.docx')

fontroot = Path('/usr/share/fonts/truetype/dejavu')
pdfmetrics.registerFont(TTFont('DejaVu', str(fontroot/'DejaVuSans.ttf')))
pdfmetrics.registerFont(TTFont('DejaVu-Bold', str(fontroot/'DejaVuSans-Bold.ttf')))
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='RU', fontName='DejaVu', fontSize=9, leading=13, spaceAfter=7))
styles.add(ParagraphStyle(name='RUtitle', fontName='DejaVu-Bold', fontSize=17, leading=22, spaceAfter=12))
styles.add(ParagraphStyle(name='RUhead', fontName='DejaVu-Bold', fontSize=12, leading=16, spaceBefore=10, spaceAfter=8))
styles.add(ParagraphStyle(name='RUquestion', fontName='DejaVu-Bold', fontSize=10, leading=14, spaceBefore=12, spaceAfter=5))
styles.add(ParagraphStyle(name='RUcell', fontName='DejaVu', fontSize=7.8, leading=10))
story=[]
def p(s, style='RU'):return Paragraph(escape(s),styles[style])
def pdf_table(headers, rows, widths):
    data=[[p(x,'RUcell') for x in headers]]+[[p(x,'RUcell') for x in row] for row in rows]
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eef7')),
        ('VALIGN',(0,0),(-1,-1),'TOP'),
        ('GRID',(0,0),(-1,-1),.3,colors.HexColor('#b9c4d2')),
        ('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),
        ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
    story.append(t)

story += [p(title,'RUtitle'),p(intro),p('Соединения: части 1–3','RUhead')]
pdf_table(['Устройства','Порты','Кабель'], connections, [164,176,175])
story.append(p('Адресация из исходного файла','RUhead'))
pdf_table(['Устройство','Интерфейс','IP-адрес'], addresses,[130,165,220])
story += [PageBreak(),p('Часть 4. Проверка подключений','RUtitle'),p(validation)]
for i,s in enumerate(steps,1):story.append(p(f'{i}. {s}'))
story.append(p('Ожидаемые используемые интерфейсы Router0 после установления связи:'))
pdf_table(['Интерфейс','IP-адрес','Status / Protocol'], expected,[170,170,175])
story.append(p('Serial0/0/1 и Vlan1 не используются; их состояние down не означает ошибку решения.'))
story += [p('Если возникла проблема с открытием','RUhead'),p(fallback),PageBreak(),
          p('Часть 5. Ответы по физической топологии','RUtitle')]
for q,a in answers:story += [p(q,'RUquestion'),p(a)]
SimpleDocTemplate(str(ROOT/'Задание_1_ответы.pdf'),pagesize=A4,
                  rightMargin=40,leftMargin=40,topMargin=35,bottomMargin=35).build(story)

txt = title+'\n\n'+intro+'\n\nСоединения:\n'
for i,(a,b,c) in enumerate(connections,1):txt+=f'{i}. {a}: {b}; {c}.\n'
txt+='\nПроверка:\n'+validation+'\n\n'
for i,s in enumerate(steps,1):txt+=f'{i}. {s}\n\n'
txt+='\nОтветы к части 5:\n\n'
for q,a in answers:txt+=q+'\n'+a+'\n\n'
txt+='\nОбходной путь при ошибке открытия:\n'+fallback+'\n'
(ROOT/'Задание_1_ответы.txt').write_text(txt)

with zipfile.ZipFile(ROOT/'Задание_1_решение.zip','w',zipfile.ZIP_DEFLATED) as z:
    for name in ['Задание_1_соединения.pka','Задание_1_топология.pkt',
                 'Задание_1_ответы.docx','Задание_1_ответы.pdf','Задание_1_ответы.txt']:
        z.write(ROOT/name,arcname=name)
print('Created DOCX, PDF, TXT and ZIP.')
