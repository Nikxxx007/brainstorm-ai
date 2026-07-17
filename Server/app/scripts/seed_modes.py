from app.services.mode_service import ModeService


def main() -> None:
    for mode in ModeService().list_modes():
        print(f"{mode['key']}: {mode['name']}")


if __name__ == "__main__":
    main()
