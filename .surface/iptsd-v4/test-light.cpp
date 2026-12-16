#include <core/generic/dft.hpp>
#include <cassert>
using namespace iptsd;
int main() {
    core::DeviceInfo info{};
    info.vendor=0x045e;
    info.product=0x0c37;
    ipts::protocol::dft::Row rows[2]{};
    rows[0].real[3]=100; rows[0].real[4]=300; rows[0].real[5]=100;
    ipts::samples::DftWindow d{};
    d.type=ipts::protocol::dft::Type::Position;
    d.width=d.height=32;
    d.x=rows; d.y=rows;
    auto sample=[&](core::DftStylus &pen,unsigned mag,bool on){
        rows[0].magnitude=mag/2;
        assert(pen.input(d));
        auto s=pen.get_stylus();
        assert(s.proximity==(mag!=0));
        assert(s.contact==on);
        assert(s.pressure==(on?0.01:0.0));
    };
    unsetenv("IPTSD_SP8_LIGHT_TOUCH");
    core::DftStylus stock({},info);
    sample(stock,525566,false);
    auto test_profile=[&](const char *profile,unsigned start){
        setenv("IPTSD_SP8_LIGHT_TOUCH",profile,1);
        core::DftStylus pen({},info);
        sample(pen,55446,false);
        sample(pen,start-2,false);
        sample(pen,start,true);
        sample(pen,start-25000,true);
        sample(pen,start-25002,false);
        sample(pen,start-10000,false);
        sample(pen,525566,true);
        sample(pen,0,false);
        sample(pen,start-10000,false);
    };
    test_profile("1",435000);
    test_profile("v3",435000);
    test_profile("v4",475000);
    test_profile("firm",505000);
    info.product=0;
    core::DftStylus other({},info);
    sample(other,525566,false);
}
