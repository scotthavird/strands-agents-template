#!/bin/bash

# Set proper locale for handling UTF-8 characters
export LC_ALL=C
export LANG=C

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 your_project_name"
    echo "Example: $0 my_awesome_project"
    exit 1
fi

PROJECT_NAME=$1
PROJECT_NAME_PASCAL=$(echo "$PROJECT_NAME" | perl -pe 's/(^|_)./uc($&)/ge;s/_//g')

echo "🚀 Setting up your project: $PROJECT_NAME"

echo "📁 Renaming directories..."
if [ -d "src/strands_template" ]; then
    mkdir -p "src/$PROJECT_NAME"
    cp -r src/strands_template/* "src/$PROJECT_NAME/"
    rm -r src/strands_template
fi

echo "📝 Updating file contents..."
find . -type f -not -path '*/\.*' -not -path '*/venv/*' -not -name 'setup.sh' -exec sed -i.bak "s/strands_template/$PROJECT_NAME/g" {} +
find . -type f -not -path '*/\.*' -not -path '*/venv/*' -not -name 'setup.sh' -exec sed -i.bak "s/StrandsTemplate/$PROJECT_NAME_PASCAL/g" {} +

echo "📝 Updating README.md..."
if [ -f "README.md" ]; then
    sed -i.bak "s/# Strands Agents Template/# $PROJECT_NAME_PASCAL/" README.md
fi

find . -name "*.bak" -type f -delete

echo "📦 Updating project metadata..."
sed -i.bak "s/name = \"strands_template\"/name = \"$PROJECT_NAME\"/" pyproject.toml
sed -i.bak "s/StrandsTemplate/$PROJECT_NAME_PASCAL/" pyproject.toml
rm -f pyproject.toml.bak

echo "✨ Initial setup complete!"
echo

echo "📝 Let's update your project details:"
echo

# Answers reach perl through the environment, so no character in them is treated as code.
toml_string() {
    TEXT="$1" perl -e '$_ = $ENV{TEXT}; s/(["\\])/\\$1/g; print "\"$_\""'
}

set_in_pyproject() {
    KEY="$1" VALUE="$2" perl -pi -e 's/^\Q$ENV{KEY}\E = .*/$ENV{KEY} = $ENV{VALUE}/' pyproject.toml
}

read -r -p "Enter project description (press Enter to skip): " PROJECT_DESCRIPTION
if [ ! -z "$PROJECT_DESCRIPTION" ]; then
    set_in_pyproject description "$(toml_string "$PROJECT_DESCRIPTION")"
    TEXT="$PROJECT_DESCRIPTION" perl -pi -e '$_ .= "\n$ENV{TEXT}\n" if $. == 1' README.md
fi

echo "Enter author details:"
read -r -p "Name (press Enter to skip): " AUTHOR_NAME
read -r -p "Email (press Enter to skip): " AUTHOR_EMAIL

if [ ! -z "$AUTHOR_NAME" ] || [ ! -z "$AUTHOR_EMAIL" ]; then
    if [ -z "$AUTHOR_EMAIL" ]; then
        set_in_pyproject authors "[{ name = $(toml_string "$AUTHOR_NAME") }]"
    elif [ -z "$AUTHOR_NAME" ]; then
        set_in_pyproject authors "[{ email = $(toml_string "$AUTHOR_EMAIL") }]"
    else
        set_in_pyproject authors "[{ name = $(toml_string "$AUTHOR_NAME"), email = $(toml_string "$AUTHOR_EMAIL") }]"
    fi
fi

echo
echo "📚 Would you like to update the README.md now? (y/N)"
read -r response
if [[ "$response" =~ ^([yY][eE][sS]|[yY])+$ ]]; then
    if command -v nano >/dev/null 2>&1; then
        nano README.md
    elif command -v vim >/dev/null 2>&1; then
        vim README.md
    else
        echo "Please manually edit README.md with your preferred editor"
    fi
fi

echo
echo "🎉 Setup complete! Your project is ready to go!"
echo
echo "Next steps:"
echo "1. Review pyproject.toml if you need to make additional changes"
echo "2. Copy .env.example to .env and add your provider credentials"
echo "3. docker compose build && docker compose run --rm agent python -m $PROJECT_NAME.main"

echo
echo "📄 Would you like to set up your environment file now? (y/N)"
read -r response
if [[ "$response" =~ ^([yY][eE][sS]|[yY])+$ ]]; then
    if [ -e ".env" ]; then
        echo "✅ Kept your existing .env file"
    elif [ -f ".env.example" ]; then
        cp .env.example .env
        echo "✅ Created .env file"
        echo "⚠️  Remember to add either AWS Bedrock credentials or ANTHROPIC_API_KEY before running."
    else
        echo "❌ .env.example not found!"
    fi
fi

echo
echo "🐳 Would you like to build the Docker image now? (y/N)"
read -r response
if [[ "$response" =~ ^([yY][eE][sS]|[yY])+$ ]]; then
    if ! command -v docker >/dev/null 2>&1; then
        echo "❌ Docker is not installed. Please install Docker first."
    else
        if [ -f "docker-compose.yml" ]; then
            echo "🚀 Building Docker image..."
            docker compose build
        else
            echo "❌ docker-compose.yml not found!"
        fi
    fi
fi
