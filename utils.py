import os


def gdrive_path(gdrive_mount: str, path: str) -> str:
    return f"{gdrive_mount}{path}"

def is_image_file(file: str) -> bool:
    return (
        file.lower().endswith(".png")
        or file.lower().endswith(".jpg")
        or file.lower().endswith(".jpeg")
    )

def image_files(image_folder_path: str) -> list[str]:
    return [file for file in os.listdir(image_folder_path) if is_image_file(file)]
