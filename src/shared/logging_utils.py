"""
Unified logging utilities for Text-to-CadQuery project.

Provides structured logging for training, evaluation, and data generation processes.
"""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any


class ProjectLogger:
    """Base logger class with common functionality."""

    def __init__(self, name: str, log_dir: str, level=logging.INFO):
        """
        Initialize logger.

        Args:
            name: Logger name (e.g., "training_phase2")
            log_dir: Directory to store log files
            level: Logging level
        """
        self.name = name
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # Generate timestamped log file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file = self.log_dir / f"{name}_{timestamp}.log"

        # Configure logger
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)
        self.logger.handlers.clear()  # Clear existing handlers

        # File handler
        fh = logging.FileHandler(self.log_file, encoding='utf-8')
        fh.setLevel(level)

        # Console handler
        ch = logging.StreamHandler()
        ch.setLevel(level)

        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        fh.setFormatter(formatter)
        ch.setFormatter(formatter)

        self.logger.addHandler(fh)
        self.logger.addHandler(ch)

    def info(self, message: str):
        """Log info message."""
        self.logger.info(message)

    def warning(self, message: str):
        """Log warning message."""
        self.logger.warning(message)

    def error(self, message: str):
        """Log error message."""
        self.logger.error(message)

    def debug(self, message: str):
        """Log debug message."""
        self.logger.debug(message)

    def separator(self, char='=', length=60):
        """Log a separator line."""
        self.logger.info(char * length)


class TrainingLogger(ProjectLogger):
    """Specialized logger for training processes."""

    def __init__(self, phase: str, stage: str):
        """
        Initialize training logger.

        Args:
            phase: Phase name (e.g., "phase2")
            stage: Training stage (e.g., "stage1", "stage2")
        """
        name = f"{phase}_{stage}_training"
        super().__init__(name, log_dir="logs/training")

    def log_config(self, config: Dict[str, Any]):
        """Log training configuration."""
        self.separator()
        self.info("Training Configuration")
        self.separator()
        for key, value in config.items():
            self.info(f"  {key}: {value}")
        self.separator()

    def log_epoch(self, epoch: int, loss: float, lr: float, metrics: Dict[str, float] = None):
        """
        Log epoch results.

        Args:
            epoch: Epoch number
            loss: Training loss
            lr: Learning rate
            metrics: Optional additional metrics
        """
        msg = f"Epoch {epoch}: Loss={loss:.4f}, LR={lr:.6f}"
        if metrics:
            metric_str = ", ".join([f"{k}={v:.4f}" for k, v in metrics.items()])
            msg += f", {metric_str}"
        self.info(msg)

    def log_checkpoint(self, step: int, path: str):
        """Log checkpoint save event."""
        self.info(f"Checkpoint saved at step {step}: {path}")

    def log_completion(self, total_time: float, final_loss: float):
        """Log training completion."""
        self.separator()
        self.info("Training Completed")
        self.info(f"  Total Time: {total_time:.2f}s ({total_time/60:.2f} min)")
        self.info(f"  Final Loss: {final_loss:.4f}")
        self.separator()


class EvaluationLogger(ProjectLogger):
    """Specialized logger for evaluation processes."""

    def __init__(self, phase: str, version: str):
        """
        Initialize evaluation logger.

        Args:
            phase: Phase name (e.g., "phase2")
            version: Version name (e.g., "v3")
        """
        name = f"{phase}_{version}_evaluation"
        super().__init__(name, log_dir="logs/evaluation")

    def log_start(self, total_samples: int):
        """Log evaluation start."""
        self.separator()
        self.info(f"Starting Evaluation: {total_samples} samples")
        self.separator()

    def log_sample_result(self, sample_id: int, level: int, success: bool, error: str = None):
        """
        Log individual sample evaluation result.

        Args:
            sample_id: Sample index
            level: Highest validation level passed (1-4)
            success: Whether sample fully passed
            error: Error message if failed
        """
        status = "PASS" if success else f"FAIL (level {level})"
        msg = f"Sample {sample_id}: {status}"
        if error:
            msg += f" - {error}"
        self.info(msg)

    def log_statistics(self, stats: Dict[str, Any]):
        """
        Log evaluation statistics.

        Args:
            stats: Dictionary with statistics (pass rates, error counts, etc.)
        """
        self.separator()
        self.info("Evaluation Statistics")
        self.separator()
        for key, value in stats.items():
            if isinstance(value, float):
                self.info(f"  {key}: {value:.2%}" if value <= 1 else f"  {key}: {value:.2f}")
            else:
                self.info(f"  {key}: {value}")
        self.separator()


class DataGenerationLogger(ProjectLogger):
    """Specialized logger for data generation processes."""

    def __init__(self, version: str):
        """
        Initialize data generation logger.

        Args:
            version: Data version (e.g., "v3")
        """
        name = f"data_generation_{version}"
        super().__init__(name, log_dir="logs/data_generation")

    def log_generation_start(self, mode: str, total_samples: int):
        """Log data generation start."""
        self.separator()
        self.info(f"Data Generation Started: {mode} mode")
        self.info(f"  Target samples: {total_samples}")
        self.separator()

    def log_validation_failure(self, sample_id: int, error: str):
        """Log sample validation failure."""
        self.warning(f"Sample {sample_id} validation failed: {error}")

    def log_generation_complete(self, generated: int, target: int, failures: int):
        """Log data generation completion."""
        self.separator()
        self.info("Data Generation Completed")
        self.info(f"  Generated: {generated}/{target} ({generated/target*100:.1f}%)")
        self.info(f"  Failures: {failures}")
        self.separator()


# Convenience function
def get_logger(logger_type: str, **kwargs) -> ProjectLogger:
    """
    Factory function to get appropriate logger.

    Args:
        logger_type: Type of logger ("training", "evaluation", "data_generation")
        **kwargs: Logger-specific arguments

    Returns:
        Appropriate logger instance
    """
    if logger_type == "training":
        return TrainingLogger(kwargs.get("phase"), kwargs.get("stage"))
    elif logger_type == "evaluation":
        return EvaluationLogger(kwargs.get("phase"), kwargs.get("version"))
    elif logger_type == "data_generation":
        return DataGenerationLogger(kwargs.get("version"))
    else:
        raise ValueError(f"Unknown logger type: {logger_type}")


if __name__ == "__main__":
    # Test loggers
    print("Testing logging system...")

    # Test training logger
    train_logger = TrainingLogger(phase="phase2", stage="test")
    train_logger.log_config({
        "model": "deepseek-coder-6.7b",
        "batch_size": 4,
        "learning_rate": 1e-4
    })
    train_logger.log_epoch(1, 1.234, 0.0001, {"accuracy": 0.85})
    train_logger.log_checkpoint(100, "checkpoints/test/checkpoint-100")
    train_logger.log_completion(3600, 0.123)

    # Test evaluation logger
    eval_logger = EvaluationLogger(phase="phase2", version="v3")
    eval_logger.log_start(100)
    eval_logger.log_sample_result(1, 4, True)
    eval_logger.log_sample_result(2, 2, False, "Syntax error")
    eval_logger.log_statistics({
        "pass@1_full": 0.85,
        "pass@1_level3": 0.90,
        "syntax_errors": 10
    })

    # Test data generation logger
    data_logger = DataGenerationLogger(version="v3")
    data_logger.log_generation_start("train", 4000)
    data_logger.log_validation_failure(15, "Invalid constraint reference")
    data_logger.log_generation_complete(3980, 4000, 20)

    print(f"\nLogs written to:")
    print(f"  {train_logger.log_file}")
    print(f"  {eval_logger.log_file}")
    print(f"  {data_logger.log_file}")
