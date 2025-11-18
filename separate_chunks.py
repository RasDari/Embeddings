from docx import Document
import re
import json

def parse_text_by_double_newlines(file_path):
    """
    Парсинг WORD файла с экспертными данными. Возвращает JSON со всеми

    :param file_path:
    :return:
    """
    source = Document(file_path)
    paras = source.paragraphs

    texts = []

    for i, paragraph in enumerate(paras):
        if paragraph.style.name == 'Heading 1':  # Проверка стиля заголовка
            texts.append('#' + paragraph.text)
            texts.append('')
        elif paragraph.style.name == 'Heading 2':  # Проверка стиля заголовка
            texts.append('##' + paragraph.text)
            texts.append('')
        elif paragraph.style.name == 'Heading 3':  # Проверка стиля заголовка
            texts.append('###' + paragraph.text)
            texts.append('')
        else:
            texts.append(paragraph.text.strip())

    text = "\n".join(texts).replace('[type:', '\n[type:')
    with open('text.txt', 'w', encoding='utf-8') as f:
        f.write(text)


    # Разделяем по двум или более переносам строк
    blocks = re.split(r'\n\s*\n', text)
    result = []

    # Регулярные выражения для поиска заголовков
    header_pattern = re.compile(r'^(?P<hashes>#{1,3})(?P<name>.+)', re.MULTILINE)
    text_pattern = re.compile(r'\[type:(.+?)\](.*?)(?:\s*\n\[tags:(.+?)\])?$', re.IGNORECASE | re.DOTALL)

    current_topic = None
    current_subtopic = None
    current_subtopic_name = None

    for block in blocks:
        # Ищем заголовки
        header_match = header_pattern.findall(block.strip())
        if header_match:
            for hash, name in header_match:
                if hash == '#':
                    current_topic = name.strip()
                    current_subtopic = None
                    current_subtopic_name = None
                elif hash == '##':
                    current_subtopic = name.strip()
                    current_subtopic_name = None
                elif hash == '###':
                    current_subtopic_name = name.strip()

        else:
            text_match = text_pattern.findall(block.strip())

            for type_, text, tags in text_match:
                item = {
                    'topic': current_topic,
                    'subtopic': current_subtopic,
                    'subtopic_name': current_subtopic_name,
                    'tag': tags.split(', '),
                    'type': type_.strip(),
                    'text': text.strip().replace('[tags:]', '')
                }

                result.append(item)

    return result

file_path = 'NAN_Chunks.docx'
json_list = parse_text_by_double_newlines(file_path)

with open('chunks.json', 'w', encoding = 'utf-8') as f:
    json.dump([d for d in json_list if d['type'] != 'Format'], f, ensure_ascii = False, indent = 2)

with open('format.json', 'w', encoding = 'utf-8') as f:
    json.dump([d for d in json_list if d['type'] == 'Format'], f, ensure_ascii = False, indent = 2)
