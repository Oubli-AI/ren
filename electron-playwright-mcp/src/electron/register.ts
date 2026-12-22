if (process.versions.electron) {
  void import("./index.js").then(({ registerElectronPlaywrightMcp }) => {
    void registerElectronPlaywrightMcp();
  });
}
