# Injected by build-rpm.sh from pyproject.toml; never maintain another version here.
%{!?p2s_version:%{error:Define p2s_version from pyproject.toml}}
%bcond_without extension

Name:           project2screen
Version:        %{p2s_version}
Release:        1%{?dist}
Summary:        Fedora wireless display diagnostics and GTK launcher
License:        MIT
URL:            https://github.com/CherrugDeveloper/project2screen
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  python3-devel
BuildRequires:  python3-pip
BuildRequires:  pyproject-rpm-macros
BuildRequires:  python3-hatchling
BuildRequires:  python3-pytest
BuildRequires:  python3-gobject
BuildRequires:  gobject-introspection
BuildRequires:  gtk4
BuildRequires:  libadwaita
BuildRequires:  glibc-langpack-it
Requires:       python3-gobject
Requires:       gobject-introspection
Requires:       gtk4
Requires:       libadwaita
Requires:       gnome-network-displays
Requires:       polkit

%description
Wireless display diagnostics, deliberate setup and GNOME Network Displays
integration, with a GTK desktop interface and GNOME Shell extension.

%prep
%autosetup

%generate_buildrequires
%pyproject_buildrequires

%build
%pyproject_wheel

%install
%pyproject_install
%pyproject_save_files -l project2screen
# Install Italian translations
mkdir -p %{buildroot}%{_datadir}/locale/it/LC_MESSAGES
cp -a locale/it/LC_MESSAGES/*.mo %{buildroot}%{_datadir}/locale/it/LC_MESSAGES/
install -Dpm0644 data/io.github.CherrugDeveloper.Project2Screen.desktop \
    %{buildroot}%{_datadir}/applications/io.github.CherrugDeveloper.Project2Screen.desktop
install -Dpm0644 data/icons/hicolor/scalable/apps/io.github.CherrugDeveloper.Project2Screen.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/io.github.CherrugDeveloper.Project2Screen.svg
%if %{with extension}
mkdir -p %{buildroot}%{_datadir}/gnome-shell/extensions
cp -a extension/project2screen@CherrugDeveloper.github.io \
    %{buildroot}%{_datadir}/gnome-shell/extensions/
%endif

%check
# No display in rpmbuild: optional widget tests skip; CI also tests them under Xvfb.
%pytest

%files -f %{pyproject_files}
%doc README.md CHANGELOG.md
%license LICENSE
%{_bindir}/p2s
%{_bindir}/p2s-gui
%{_datadir}/applications/io.github.CherrugDeveloper.Project2Screen.desktop
%{_datadir}/icons/hicolor/scalable/apps/io.github.CherrugDeveloper.Project2Screen.svg
%{_datadir}/locale/it/LC_MESSAGES/
%if %{with extension}
%{_datadir}/gnome-shell/extensions/project2screen@CherrugDeveloper.github.io/
%endif

%changelog
* Thu Nov 05 2026 CherrugDeveloper - 0.2.0-1
- Ship GTK application and GNOME quick settings extension with CLI diagnostics.
* Tue Nov 03 2026 CherrugDeveloper
- Initial Fedora packaging with shared CLI and GTK interface.