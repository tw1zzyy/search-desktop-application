$obsoleteFiles = @(
    "app\models\category.py",
    "app\models\manufacturer.py",
    "app\repositories\category_repository.py",
    "app\repositories\manufacturer_repository.py",
    "app\services\category_service.py",
    "app\services\manufacturer_service.py",
    "tests\test_category_service.py",
    "tests\test_manufacturer_service.py"
)

foreach ($file in $obsoleteFiles) {
    if (Test-Path $file) {
        Remove-Item $file -Force
        Write-Host "Removed: $file"
    }
}

Get-ChildItem app, tests -Directory -Filter __pycache__ -Recurse -ErrorAction SilentlyContinue |
    Remove-Item -Recurse -Force
