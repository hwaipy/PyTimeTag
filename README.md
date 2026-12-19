# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/hwaipy/PyTimeTag/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                                     |    Stmts |     Miss |   Cover |   Missing |
|----------------------------------------- | -------: | -------: | ------: | --------: |
| pytimetag/Analyser.py                    |       85 |       12 |     86% |29, 39-41, 56, 62-64, 96, 98, 100, 102-103 |
| pytimetag/\_\_init\_\_.py                |        9 |        0 |    100% |           |
| pytimetag/analysers/CounterAnalyser.py   |       31 |        5 |     84% |     34-38 |
| pytimetag/analysers/EncodingAnalyser.py  |       98 |       45 |     54% |40, 60-76, 80-91, 95-98, 101-115 |
| pytimetag/analysers/HistogramAnalyser.py |       86 |       48 |     44% |44-47, 51-83, 87-105 |
| pytimetag/analysers/\_\_init\_\_.py      |        0 |        0 |    100% |           |
| pytimetag/datablock.py                   |      253 |       56 |     78% |61, 65, 190, 193, 219, 222, 245-247, 291-326, 329-359 |
| pytimetag/datablockserialJIT.py          |      147 |      135 |      8% |8-26, 31-71, 77-103, 108-157, 163-170 |
| pytimetag/datablockv2.py                 |      286 |      197 |     31% |11-50, 58-89, 95-100, 105-120, 126-135, 140-167, 172-212, 223-234, 239-241, 246-254, 293, 308, 313 |
| pytimetag/device/SerutekTimeTag.py       |      411 |      113 |     73% |53, 56, 78-95, 105-106, 131, 146, 158, 176, 181, 196, 199-200, 208, 224-225, 253-254, 264, 271, 276, 280-282, 330, 332, 334, 338, 340, 343, 346, 370, 374-376, 380, 382, 389, 399-401, 411, 439, 448, 450, 463-468, 473, 491-493, 496-497, 505, 516, 518-519, 523-525, 531, 538-539, 549, 553, 557-558, 562-564, 566, 577-603, 607, 616, 631-647 |
| pytimetag/device/Simulator.py            |      345 |       68 |     80% |112, 115, 169, 171, 181, 186-187, 193, 222, 225, 228-229, 232-233, 247-249, 255, 274, 303, 309-310, 341-344, 350, 357, 366, 369, 373, 382, 391, 397, 400, 404, 415, 435, 437-438, 468, 493-530 |
| pytimetag/device/SwabianSimulator.py     |       11 |        4 |     64% | 29-37, 41 |
| pytimetag/device/\_\_init\_\_.py         |        5 |        0 |    100% |           |
| pytimetag/device/base.py                 |       42 |        0 |    100% |           |
| pytimetag/device/datablock\_packer.py    |      323 |       64 |     80% |35-38, 44-58, 64, 67, 74-79, 84-102, 178, 220, 239, 248, 250-252, 271, 307, 322, 324, 356, 362, 365, 397, 457-459 |
| pytimetag/device/instance\_manager.py    |      272 |      157 |     42% |64, 66, 69-71, 80-81, 115-116, 139-239, 253, 258, 280-291, 343-421, 427, 432-435, 443, 467-532, 557, 562, 566-569, 574, 578-589, 592 |
| pytimetag/device/manager.py              |       32 |       16 |     50% |19, 23, 26-34, 43-45, 64-67 |
| pytimetag/device/source\_registry.py     |       14 |        5 |     64% | 30, 40-43 |
| pytimetag/device/sources/\_\_init\_\_.py |        0 |        0 |    100% |           |
| pytimetag/gui/\_\_init\_\_.py            |        0 |        0 |    100% |           |
| pytimetag/gui/acquisition.py             |      276 |       75 |     73% |100-105, 108-109, 120-122, 127, 130, 140, 143, 147, 150-158, 168-173, 188, 197-198, 201-219, 222, 235-248, 261-262, 282-284, 321-322, 341, 363 |
| pytimetag/gui/config.py                  |       73 |       26 |     64% |16-26, 65-75, 100, 104, 107-109 |
| pytimetag/storage.py                     |      221 |       50 |     77% |59, 75, 78, 105, 108-111, 117, 125, 127, 129, 150-151, 165, 171, 173-177, 234, 240, 287-307, 317-334, 352-368 |
| tests/\_\_init\_\_.py                    |        8 |        0 |    100% |           |
| tests/testAnalyser.py                    |      149 |        1 |     99% |       198 |
| tests/testDataBlock.py                   |      137 |        1 |     99% |       285 |
| tests/testDataBlockCodecs.py             |      146 |        0 |    100% |           |
| tests/testDataBlockPacker.py             |      158 |        1 |     99% |       224 |
| tests/testGuiAcquisition.py              |       59 |        1 |     98% |       125 |
| tests/testSerutekGui.py                  |       57 |        2 |     96% |   33, 105 |
| tests/testSerutekTimeTag.py              |      158 |        2 |     99% |   72, 252 |
| tests/testSimulator.py                   |      289 |        4 |     99% |47, 80, 307, 497 |
| tests/testStorageDuckDB.py               |       67 |        1 |     99% |       158 |
| **TOTAL**                                | **4248** | **1089** | **74%** |           |


## Setup coverage badge

Below are examples of the badges you can use in your main branch `README` file.

### Direct image

[![Coverage badge](https://raw.githubusercontent.com/hwaipy/PyTimeTag/python-coverage-comment-action-data/badge.svg)](https://htmlpreview.github.io/?https://github.com/hwaipy/PyTimeTag/blob/python-coverage-comment-action-data/htmlcov/index.html)

This is the one to use if your repository is private or if you don't want to customize anything.

### [Shields.io](https://shields.io) Json Endpoint

[![Coverage badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/hwaipy/PyTimeTag/python-coverage-comment-action-data/endpoint.json)](https://htmlpreview.github.io/?https://github.com/hwaipy/PyTimeTag/blob/python-coverage-comment-action-data/htmlcov/index.html)

Using this one will allow you to [customize](https://shields.io/endpoint) the look of your badge.
It won't work with private repositories. It won't be refreshed more than once per five minutes.

### [Shields.io](https://shields.io) Dynamic Badge

[![Coverage badge](https://img.shields.io/badge/dynamic/json?color=brightgreen&label=coverage&query=%24.message&url=https%3A%2F%2Fraw.githubusercontent.com%2Fhwaipy%2FPyTimeTag%2Fpython-coverage-comment-action-data%2Fendpoint.json)](https://htmlpreview.github.io/?https://github.com/hwaipy/PyTimeTag/blob/python-coverage-comment-action-data/htmlcov/index.html)

This one will always be the same color. It won't work for private repos. I'm not even sure why we included it.

## What is that?

This branch is part of the
[python-coverage-comment-action](https://github.com/marketplace/actions/python-coverage-comment)
GitHub Action. All the files in this branch are automatically generated and may be
overwritten at any moment.