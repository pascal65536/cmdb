import os
import fnmatch

ignore_this = [
    "collect_files.py",
    "collected_files.txt",
    "collected_files.txt",
    "rss_aggregator.log",
    "rss.txt",
]


def should_ignore_dir(dirname):
    """
    Проверяет, нужно ли игнорировать директорию
    """
    ignore_patterns = [
        ".cache",
        ".env",
        ".git",
        ".idea",
        ".mypy_cache",
        ".pytest_cache",
        ".venv",
        ".vscode",
        "__pycache__",
        "build",
        "data",
        "dist",
        "egg-info",
        "env",
        "fixtures",
        "instance",
        "log",
        "old",
        "minerva-plugin",
        "node_modules",
        "settings",
        "venv",
    ]
    return any(fnmatch.fnmatch(dirname, pattern) for pattern in ignore_patterns)


def collect_files(root_dir, extensions):
    """
    Собирает файлы с заданными расширениями, игнорируя системные папки
    """
    matched_files = []
    for foldername, subfolders, filenames in os.walk(root_dir):
        subfolders[:] = [d for d in subfolders if not should_ignore_dir(d)]
        for filename in [f for f in filenames if f not in ignore_this]:
            if any(filename.endswith(ext) for ext in extensions):
                full_path = os.path.join(foldername, filename)
                relative_path = os.path.relpath(full_path, root_dir)
                matched_files.append((full_path, relative_path))
    return matched_files


def count_lines(text):
    """
    Считает количество строк в тексте
    """
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def merge_files_to_txt(output_file, root_dir, extensions):
    """
    Объединяет содержимое всех найденных файлов в один txt файл
    """
    files = collect_files(root_dir, extensions)
    if not files:
        print("Не найдено ни одного файла.")
        return

    total_lines = 0

    with open(output_file, "w", encoding="utf-8") as outfile:
        for full_path, rel_path in sorted(files, key=lambda x: x[1]):
            try:
                with open(full_path, "r", encoding="utf-8") as infile:
                    content = infile.read()

                line_count = count_lines(content)
                total_lines += line_count

                outfile.write(f"{'=' * 80}\n")
                outfile.write(f"Путь: {rel_path}\n")
                outfile.write(f"Строк: {line_count}\n")
                outfile.write(f"{'=' * 80}\n")
                outfile.write(content)
                if content and not content.endswith("\n"):
                    outfile.write("\n")
                outfile.write(f"\n{'#' * 80}\n\n")

                print(f"Добавлен: {rel_path} ({line_count} строк)")
            except Exception as e:
                print(f"Ошибка при чтении {rel_path}: {e}")
                outfile.write(f"{'=' * 80}\n")
                outfile.write(f"Путь: {rel_path}\n")
                outfile.write(f"ОШИБКА ЧТЕНИЯ: {e}\n")
                outfile.write(f"{'=' * 80}\n\n")

        outfile.write(f"\n{'=' * 80}\n")
        outfile.write(f"ИТОГО ФАЙЛОВ: {len(files)}\n")
        outfile.write(f"ИТОГО СТРОК ВО ВСЕХ ФАЙЛАХ: {total_lines}\n")
        outfile.write(f"{'=' * 80}\n")

    print(f"\nГотово! Все файлы собраны в {output_file}")
    print(f"Всего обработано файлов: {len(files)}")
    print(f"Всего строк в содержимом файлов: {total_lines}")


if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    extensions = [".py", ".html", ".md", ".txt", ".sh", ".yml", ".ini", ".cfg", ".json", ".j2"]
    output_filename = "collected_files.txt"
    output_path = os.path.join(current_dir, output_filename)
    print(f"Поиск файлов в: {current_dir}")
    merge_files_to_txt(output_path, current_dir, extensions)
