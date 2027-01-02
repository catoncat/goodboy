set -eu
size() { find "$@" \( -type f -o -type l \) -printf '%i %s\n' | awk '!s[$1]++ {sum+=$2} END{print sum}'; }
cp -R /stage/kit /opt/goodboy
mkdir /tmp/tas
tar -xzf /stage/tas.tgz --strip-components=1 -C /tmp/tas
ln -s /usr/local/lib/tas/tas /tmp/tas-link
cp -r /stage/goodboy /tmp/r
cp -r /stage/tas /tmp/t
cd /tmp/r
/opt/goodboy/goodboy build build/dev jobs/*.boy
build/dev --test tests/*.boy
echo "goodboy-dev $(size /opt/goodboy /tmp/r)"
/opt/goodboy/goodboy release build/app jobs/*.boy
echo "goodboy-app $(size build/app)"
cd /tmp/t
mkdir -p build/dev
/tmp/tas/tas build --no-pe main.tas -o build/dev/arena
/tmp/tas/tas test tests/all_test.tas -o build/dev/tests
build/dev/tests > /dev/null
echo "tas-dev $(size /tmp/tas /tmp/tas-link /tmp/t)"
echo "tas-app $(size build/dev/arena)"
