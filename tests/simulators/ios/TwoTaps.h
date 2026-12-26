#import <UIKit/UIKit.h>
@interface TwoTaps : NSObject
// two touches with the times of a person's finger: down for `down` seconds each, `gap` seconds apart
+ (NSString *)at:(CGPoint)p down:(double)down gap:(double)gap;
@end
