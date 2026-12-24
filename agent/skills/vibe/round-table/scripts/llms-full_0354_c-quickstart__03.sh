git clone --recurse-submodules https://github.com/livekit/client-sdk-cpp.git
cd client-sdk-cpp

# Build the SDK:
# --bundle installs the SDK bundle using 'cmake --install'
# --prefix specifies where to install the SDK
./build.sh release --bundle --prefix "$HOME/livekit-sdk"

