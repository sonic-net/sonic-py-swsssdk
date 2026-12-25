import os

from setuptools import setup

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'install-requirements.txt')) as f:
    lines = [line.partition('#')[0].strip() for line in f]
dependencies = [line for line in lines if line]

high_performance_deps = [
    'hiredis>=0.1.4'
]

console_scripts={
    'sonic-db-load = swsssdk:sonic_db_dump_load',
    'sonic-db-dump = swsssdk:sonic_db_dump_load',
}

setup(
    name='swsssdk',
    version='2.0.1',
    package_dir={'swsssdk': 'src/swsssdk'},
    packages=['swsssdk'],
    package_data={'swsssdk': ['config/*.json']},
    scripts=[],
    license='Apache 2.0',
    author='SONiC Team',
    author_email='linuxnetdev@microsoft.com',
    maintainer="Thomas Booth",
    maintainer_email='thomasbo@microsoft.com',
    description='Switch State service Python utility library.',
    install_requires=dependencies,
    extras_require={
        'high_perf': high_performance_deps
    },
    entry_points={},
    classifiers=[
        'Intended Audience :: Developers',
        'Operating System :: Linux',
        'Programming Language :: Python :: 2.7',
        'Programming Language :: Python :: 3.5',
        'Programming Language :: Python',
    ]
)
