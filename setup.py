__version__ = '0.2.0'

_classifiers = [
    'Development Status :: 4 - Beta',
    'Programming Language :: Python :: 3',
    'Programming Language :: Python :: 3.8',
    'Programming Language :: Python :: 3.9',
    'Programming Language :: Python :: 3.10',
    'Programming Language :: Python :: 3.11',
    'Programming Language :: Python :: 3.12',
    'Programming Language :: Python :: 3.13',
    'Intended Audience :: Developers',
    'License :: OSI Approved :: MIT License',
    'Topic :: Software Development :: Libraries',
    'Topic :: Utilities',
]

readme = """
XLED Plus provides addons to the XLED package. Whereas XLED provides a
python interface to Twinkly led lights, XLED Plus provides classes and
functions to make it easier to produce various effects on the lights
entirely from python: still or animated, simple or advanced,
prerecorded or created in real time.
"""

def _run_setup():
    from setuptools import setup

    setup(
        name='xled_plus',
        version=__version__,
        author='Anders Holst',
        author_email='anders.holst@ri.se',
        url='https://github.com/Anders-Holst/xled_plus',
        packages=['xled_plus', 'xled_plus.samples', 'xled_plus.gui'],
        description='Addons to the XLED package for controling Twinkly LED lights',
        long_description=readme,
        license='MIT',
        classifiers=_classifiers,
        keywords=['xled','twinkly','light-effects'],
        install_requires=['xled'],
        extras_require={
            'gui': ['colorsphere>=0.1.3', 'matplotlib'],
        },
        entry_points={
            'console_scripts': [
                'xled-colorcontrol = xled_plus.gui.xled_colorcontrol:main',
                'xled-colorpicker = xled_plus.gui.xled_colorpicker:main',
            ],
        },
    )


if __name__ == '__main__':
    _run_setup()
