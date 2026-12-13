#!/usr/bin/env bash
# Snapshot source without developer caches; build and smoke-test only inside Fedora 45.
set -euo pipefail
repo_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$repo_dir"
rpm_options=()
source_paths=(pyproject.toml LICENSE README.md CHANGELOG.md locale src tests data packaging)
if [[ ${1:-} == --without-extension && $# == 1 ]]; then
    echo 'WARNING: building without the not-yet-integrated GNOME Shell extension'
    rpm_options=(--without extension)
elif [[ $# != 0 ]]; then
    echo 'Usage: packaging/build-rpm.sh [--without-extension]' >&2
    exit 2
else
    test -f extension/project2screen@CherrugDeveloper.github.io/metadata.json || {
        echo 'Extension missing; integrate it first or explicitly use --without-extension' >&2
        exit 1
    }
    source_paths+=(extension/project2screen@CherrugDeveloper.github.io)
fi
version=$(python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')
stage_dir=$(mktemp -d)
trap 'rm -rf -- "$stage_dir"' EXIT
mkdir -p dist
tar --exclude=__pycache__ --exclude='*.pyc' --exclude=.pytest_cache \
    -czf "$stage_dir/project2screen-$version.tar.gz" \
    --transform "s,^,project2screen-$version/," "${source_paths[@]}"
cp packaging/project2screen.spec "$stage_dir/"
# Disable SELinux labels on these isolated mounts rather than relabeling the workspace.
podman run --rm --security-opt label=disable \
    -v "$stage_dir:/input:ro" -v "$repo_dir/dist:/output:rw" \
    registry.fedoraproject.org/fedora:45 bash -euxo pipefail -c '
        dnf --setopt=install_weak_deps=False install -y rpm-build python3-devel python3-pip pyproject-rpm-macros python3-hatchling \
                    python3-pytest python3-gobject gobject-introspection gtk4 libadwaita gnome-shell unzip glibc-langpack-it
        mkdir -p /root/rpmbuild/SOURCES /root/rpmbuild/SPECS
        cp /input/*.tar.gz /root/rpmbuild/SOURCES/
        cp /input/*.spec /root/rpmbuild/SPECS/
        export LANG=it_IT.UTF-8
        export LC_ALL=it_IT.UTF-8
        export LANGUAGE=it
        rpmbuild -ba --define "p2s_version $1" "${@:2}" /root/rpmbuild/SPECS/project2screen.spec
        cp /root/rpmbuild/RPMS/noarch/*.rpm /output/
        if [[ ${2:-} != --without ]]; then
            tar -xzf /input/project2screen-"$1".tar.gz -C /tmp
            cd /tmp/project2screen-"$1"
            mkdir -p dist
            gnome-extensions pack extension/project2screen@CherrugDeveloper.github.io --out-dir dist/
            unzip -l dist/*.zip
            cp dist/*.zip /output/
        fi
    ' bash "$version" "${rpm_options[@]}"
# A second clean container proves runtime dependencies are supplied by the RPM, not the builder.
podman run --rm --security-opt label=disable -v "$repo_dir/dist:/packages:ro" \
    registry.fedoraproject.org/fedora:45 bash -euxo pipefail -c '
        rpm=$(echo /packages/project2screen-$1-1*.noarch.rpm)
        test "$(echo "$rpm" | wc -l)" = 1
        dnf --setopt=install_weak_deps=False install -y "$rpm"
        test "$(p2s --version)" = "$1"
        p2s --version
        python3 -c "import project2screen.gui; import project2screen.gui.app"
    ' bash "$version"
