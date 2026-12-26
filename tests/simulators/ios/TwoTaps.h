#import <UIKit/UIKit.h>
@interface TwoTaps : NSObject
// two separate touches, the second as soon as the first is over
+ (void)at:(CGPoint)p;
@end
