from glob import glob

from setuptools import setup

package_name = 'unbeatabot'

# Every node is declared here up front so feature branches never edit this file.
# A node whose module does not exist yet fails only when you run it.
nodes = ['game_manager', 'keyboard_input', 'camera_input', 'marker_input', 'teach', 'fake_arm', 'game_view', 'web_bridge']

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
        ('share/' + package_name + '/launch', glob('launch/*.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Unbeatabot team',
    maintainer_email='eszain@users.noreply.github.com',
    description='Kinova Gen3 Lite arm that plays tic-tac-toe',
    license='MIT',
    tests_require=['pytest'],
    entry_points={'console_scripts': [f'{n} = {package_name}.{n}:main' for n in nodes]},
)
