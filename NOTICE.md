# Credits and third-party notices

HebVoice packages other people's work. The most important credit comes first.

## BlueTTS / BlueV3, by Maxim Melichov

All the speech is produced by BlueTTS and its BlueV3 model. HebVoice does not contain a speech model of its own.

- Code: https://github.com/maxmelichov/BlueTTS
- Model: https://huggingface.co/notmax123/BlueV3-onnx
- Website: https://bluetts.com

BlueTTS is distributed under this license:

```
MIT License

Copyright (c) 2025 Blue

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## RenikudPlus, by Maxim Melichov

Hebrew text to phonemes, Apache-2.0: https://huggingface.co/notmax123/RenikudPlus
`KolAI-Nikud` starts from its weights and was modified by further training.

## LibriTTS-R

The built-in BlueV3 voices, and therefore the mixes in `voices/`, come from speakers of LibriTTS-R (Koizumi et al., 2023), CC BY 4.0: https://www.openslr.org/141/
Changes: style vectors were extracted by BlueTTS, then mixed by HebVoice.
