#!/usr/bin/env bash
# Download YAMNet TFLite model and class map for edge audio classification.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MODEL_DIR="$SCRIPT_DIR/../models"

mkdir -p "$MODEL_DIR"

YAMNET_TFLITE_URL="https://storage.googleapis.com/audioset/yamnet.tflite"
CLASS_MAP_URL="https://raw.githubusercontent.com/tensorflow/models/master/research/audioset/yamnet/yamnet_class_map.csv"

echo "Downloading YAMNet TFLite model..."
if [ ! -f "$MODEL_DIR/yamnet.tflite" ]; then
    curl -L -o "$MODEL_DIR/yamnet.tflite" "$YAMNET_TFLITE_URL"
    echo "  -> yamnet.tflite downloaded"
else
    echo "  -> yamnet.tflite already exists, skipping"
fi

echo "Downloading YAMNet class map..."
if [ ! -f "$MODEL_DIR/yamnet_class_map.csv" ]; then
    curl -L -o "$MODEL_DIR/yamnet_class_map.csv" "$CLASS_MAP_URL"
    echo "  -> yamnet_class_map.csv downloaded"
else
    echo "  -> yamnet_class_map.csv already exists, skipping"
fi

echo ""
echo "Models ready in: $MODEL_DIR"
ls -lh "$MODEL_DIR"
