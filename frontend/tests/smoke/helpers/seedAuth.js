export function seedDemoAuth() {
  window.localStorage.setItem(
    'studybuilder.demo.auth.v1',
    JSON.stringify({
      name: 'Smoke Tester',
      roles: [
        'Library.Read',
        'Library.Write',
        'Library.Import',
        'Study.Read',
        'Study.Write',
        'Admin.Read',
        'Admin.Write',
      ],
    })
  )
}
