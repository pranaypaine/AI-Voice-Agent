#!/usr/bin/env python3
"""
Robust startup wrapper that configures cuDNN library paths before any imports.

This MUST be run before importing any ONNX Runtime or faster-whisper modules.
"""

import os
import sys
import logging
from pathlib import Path

# Set up logging early
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def configure_cuda_libraries():
    """Configure CUDA and cuDNN library paths"""
    
    # Get venv path
    if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        venv_path = sys.prefix
    else:
        # Try to find venv relative to script
        script_dir = Path(__file__).parent.parent
        venv_path = script_dir / "venv"
        if not venv_path.exists():
            logger.warning("Virtual environment not found, cuDNN path setup may fail")
            return False
    
    # Find all CUDA/cuDNN library paths
    lib_paths = []
    
    # NVIDIA cuDNN from pip package
    cudnn_lib = Path(venv_path) / "lib" / "python3.12" / "site-packages" / "nvidia" / "cudnn" / "lib"
    if cudnn_lib.exists():
        lib_paths.append(str(cudnn_lib))
        logger.info(f"Found cuDNN libraries: {cudnn_lib}")
    
    # NVIDIA CUDA libs
    cuda_lib = Path(venv_path) / "lib" / "python3.12" / "site-packages" / "nvidia" / "cuda_runtime" / "lib"
    if cuda_lib.exists():
        lib_paths.append(str(cuda_lib))
    
    # CTranslate2 bundled cuDNN
    ct2_lib = Path(venv_path) / "lib" / "python3.12" / "site-packages" / "ctranslate2.libs"
    if ct2_lib.exists():
        lib_paths.append(str(ct2_lib))
        logger.info(f"Found CTranslate2 cuDNN: {ct2_lib}")
    
    if not lib_paths:
        logger.warning("No cuDNN library paths found")
        return False
    
    # Check if libraries are already in LD_LIBRARY_PATH
    current_ld_path = os.environ.get("LD_LIBRARY_PATH", "")
    existing_paths = current_ld_path.split(":") if current_ld_path else []
    
    # Check if all required paths are already present
    all_present = all(path in existing_paths for path in lib_paths)
    
    if all_present:
        logger.debug("cuDNN paths already in LD_LIBRARY_PATH")
        return True
    
    # Add new paths at the beginning (highest priority)
    new_paths = []
    for path in lib_paths:
        if path not in existing_paths:
            new_paths.append(path)
    
    if new_paths:
        all_paths = new_paths + existing_paths
        os.environ["LD_LIBRARY_PATH"] = ":".join(filter(None, all_paths))
        logger.info(f"Updated LD_LIBRARY_PATH with {len(new_paths)} cuDNN path(s)")
        logger.debug(f"LD_LIBRARY_PATH: {os.environ['LD_LIBRARY_PATH']}")
        return True
    
    return True  # Paths were already present


def verify_cuda_setup():
    """Verify CUDA setup without importing heavy libraries"""
    try:
        import torch
        cuda_available = torch.cuda.is_available()
        if cuda_available:
            device_name = torch.cuda.get_device_name(0)
            logger.info(f"✓ PyTorch CUDA available: {device_name}")
        else:
            logger.warning("✗ PyTorch CUDA not available")
        return cuda_available
    except Exception as e:
        logger.warning(f"Could not verify CUDA setup: {e}")
        return False


def verify_onnx_providers():
    """Verify ONNX Runtime can access CUDA providers"""
    try:
        import onnxruntime as ort
        providers = ort.get_available_providers()
        
        has_cuda = 'CUDAExecutionProvider' in providers
        has_tensorrt = 'TensorrtExecutionProvider' in providers
        
        if has_cuda:
            logger.info(f"✓ ONNX Runtime providers: {providers}")
        else:
            logger.warning(f"✗ ONNX Runtime missing CUDA provider: {providers}")
        
        return has_cuda
    except Exception as e:
        logger.error(f"Failed to check ONNX Runtime: {e}")
        return False


# Configure libraries BEFORE any other imports
if __name__ == "__main__":
    logger.info("=" * 70)
    logger.info("Configuring CUDA/cuDNN environment...")
    logger.info("=" * 70)
    
    cuda_configured = configure_cuda_libraries()
    
    if cuda_configured:
        logger.info("\nVerifying CUDA setup...")
        cuda_ok = verify_cuda_setup()
        onnx_ok = verify_onnx_providers()
        
        if cuda_ok and onnx_ok:
            logger.info("\n✅ CUDA environment configured successfully!")
        elif cuda_ok and not onnx_ok:
            logger.warning("\n⚠️  PyTorch CUDA works but ONNX Runtime has issues")
        else:
            logger.warning("\n⚠️  CUDA setup incomplete")
    else:
        logger.warning("\n⚠️  Could not configure CUDA libraries")
    
    logger.info("=" * 70)
else:
    # When imported as a module, configure silently
    configure_cuda_libraries()
