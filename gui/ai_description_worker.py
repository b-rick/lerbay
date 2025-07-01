from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

from PySide6.QtCore import QThread, Signal

from ai.GeminiImageClassifier import GeminiImageClassifier, PromptItemSchema
from config import GoogleConfig
from gsheets.GSheetsListingInputReader import GSheetsListingInputReader, InventoryItem


@dataclass
class GenerationResult:
    image_folder: str
    success: bool
    item: InventoryItem | None = None
    error_message: str = ""

class AIDescriptionWorker(QThread):
    log_message = Signal(str)
    item_started = Signal(str)
    item_completed = Signal(str, bool, str)
    batch_started = Signal(int, int)
    batch_completed = Signal(int, int, int)
    persist_started = Signal(int)
    persist_completed = Signal(int)
    progress_updated = Signal(int)
    generation_complete = Signal(int, int)
    generation_failed = Signal(str)
    generation_cancelled = Signal()

    def __init__(
        self,
        image_folders: list[str],
        batch_size: int,
        google_config: GoogleConfig,
        listing_inputs_reader: GSheetsListingInputReader,
        ai_classifier: GeminiImageClassifier,
    ):
        super().__init__()
        self.image_folders = image_folders
        self.batch_size = batch_size
        self.google_config = google_config
        self.listing_inputs_reader = listing_inputs_reader
        self.ai_classifier = ai_classifier

        self._total_success = 0
        self._total_fail = 0
        self._processed_count = 0

    def _check_cancelled(self) -> bool:
        if self.isInterruptionRequested():
            self.log_message.emit("Cancelled by user.")
            self.generation_cancelled.emit()
            return True
        return False

    def _generate_for_item(self, image_folder: str) -> GenerationResult:
        try:
            inventory_item = self.ai_classifier.categorise_images(
                image_folder,
                log=lambda msg: self.log_message.emit(msg),
            )
            self.log_message.emit(f"Publishing {image_folder} to gsheets...")
            return GenerationResult(
                image_folder=image_folder,
                success=True,
                item=inventory_item,
            )
        except Exception as e:
            return GenerationResult(
                image_folder=image_folder,
                success=False,
                error_message=str(e),
            )

    def _process_batch(
        self, batch_items: list[str], batch_num: int
    ) -> list[GenerationResult]:
        results: list[GenerationResult] = []

        with ThreadPoolExecutor(max_workers=min(10, len(batch_items))) as executor:
            futures = {
                executor.submit(self._generate_for_item, folder): folder
                for folder in batch_items
            }

            for future in as_completed(futures):
                if self.isInterruptionRequested():
                    executor.shutdown(wait=False, cancel_futures=True)
                    return results

                folder = futures[future]
                self.item_started.emit(folder)

                try:
                    result = future.result()
                    results.append(result)
                    self.item_completed.emit(
                        folder, result.success, result.error_message
                    )
                except Exception as e:
                    result = GenerationResult(
                        image_folder=folder,
                        success=False,
                        error_message=str(e),
                    )
                    results.append(result)
                    self.item_completed.emit(folder, False, str(e))

                self._processed_count += 1
                progress = int((self._processed_count / len(self.image_folders)) * 90)
                self.progress_updated.emit(progress)

        return results

    def _persist_results(self, results: list[GenerationResult]) -> int:
        successful = [r for r in results if r.success and r.item]

        if not successful:
            return 0

        self.persist_started.emit(len(successful))
        persisted = 0

        for result in successful:
            if self.isInterruptionRequested():
                break

            try:
                self.listing_inputs_reader.update_item(result.item)
                self.log_message.emit(f"{result.image_folder} complete")
                persisted += 1
            except Exception as e:
                self.log_message.emit(f"Failed to persist {result.image_folder}: {e}")

        self.persist_completed.emit(persisted)
        return persisted

    def run(self):
        try:
            self._run_generation()
        except Exception as e:
            self.log_message.emit(f"Critical error: {e}")
            self.generation_failed.emit(str(e))

    def _run_generation(self):
        if self._check_cancelled():
            return

        batches = [
            self.image_folders[i : i + self.batch_size]
            for i in range(0, len(self.image_folders), self.batch_size)
        ]
        total_batches = len(batches)

        self.log_message.emit(
            f"Processing {len(self.image_folders)} items in {total_batches} batches"
        )

        all_results: list[GenerationResult] = []

        for batch_idx, batch_items in enumerate(batches):
            if self._check_cancelled():
                return

            batch_num = batch_idx + 1
            self.batch_started.emit(batch_num, total_batches)
            self.log_message.emit(f"Starting batch {batch_num}/{total_batches}")

            batch_results = self._process_batch(batch_items, batch_num)
            all_results.extend(batch_results)

            if self._check_cancelled():
                return

            batch_success = sum(1 for r in batch_results if r.success)
            batch_fail = len(batch_results) - batch_success
            self._total_success += batch_success
            self._total_fail += batch_fail

            self.batch_completed.emit(batch_num, batch_success, batch_fail)

            self._persist_results(batch_results)

            self.log_message.emit(
                f"Batch {batch_num} complete: {batch_success} succeeded, {batch_fail} failed"
            )

        self.progress_updated.emit(100)
        self.log_message.emit(
            f"Generation complete: {self._total_success} total successes, "
            f"{self._total_fail} total failures"
        )
        self.generation_complete.emit(self._total_success, self._total_fail)
